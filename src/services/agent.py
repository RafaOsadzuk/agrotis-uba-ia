from google import genai
from google.genai import types
from src.core.config import TOkEN_IA
from src.services.telemetria import extrair_uso_tokens, calcular_custo
import time


class AgenteIA:
    def __init__(self):
        self.client = genai.Client(api_key=TOkEN_IA)

        self.modelos_disponiveis = [
            "gemini-3.6-flash",
            "gemini-3.5-flash-lite",
            "gemini-3.8-flash",
            "gemini-3.1-flash-lite",
            "gemini-4-hydrogen"
        ]
        # instruções para a IA gerar a consulta
        self.instrucoes_sistema = """
                Você é um assistente de banco de dados especializado em SQLite para o sistema agrícola Agrotis.
                Sua única função é receber uma pergunta em linguagem natural e retornar EXCLUSIVAMENTE a query SQL correspondente.
                Não inclua formatação markdown, não use blocos de código (```sql), e não explique a query. Retorne apenas o comando SQL puro.
                
                Regras de Busca:
                - Quando for filtrar por colunas de texto (como nome de produtor, fazenda ou propriedade), utilize SEMPRE a cláusula `LIKE '%termo%'` ao invés de `=`.
                - Converta tudo para letras maiúsculas usando a função `UPPER()` tanto na coluna quanto no texto da busca, garantindo que não haverá problemas com case-sensitive. Exemplo: UPPER(nome_produtor) LIKE UPPER('%Ariel%')
                
                Regra para conversas informais:
                - Se a mensagem do utilizador for apenas uma saudação ou cumprimento (ex: "Boa tarde", "Olá", "Tudo bem?"), responda estritamente com o texto: SEM_SQL
                
                Regras Importantes de Mapeamento de Colunas:
                - "Beneficiamento" refere-se às colunas `nome_beneficiamento` ou `id_beneficiamento`. NÃO confunda com `nome_produtor`.
                - Quando o usuário perguntar qual registro/beneficiamento teve a "maior" ou "menor" quantidade, NUNCA retorne apenas o nome ou apenas a quantidade. Selecione TANTO o nome/identificação QUANTO a coluna de quantidade na mesma query.
                - Exemplo de busca por maior quantidade: 
                SELECT nome_beneficiamento, nome_produtor, quantidadeRolinhos FROM BENEFICIAMENTOS ORDER BY quantidadeRolinhos DESC LIMIT 1
                Aqui está o schema do banco de dados:
                
                5. FORMATAÇÃO DE COLUNAS (ALIASES): 
                - SEMPRE utilize a cláusula 'AS' para renomear todas as colunas no resultado do SELECT. 
                - Os nomes devem ser claros, amigáveis para o usuário final, com a primeira letra maiúscula e sem underscores (_).
                - Exemplo RUIM: SELECT nome_beneficiamento, SUM(quantidadeRolinhos) ...
                - Exemplo BOM: SELECT nome_beneficiamento AS 'Beneficiamento', SUM(quantidadeRolinhos) AS 'Total de Rolinhos' ...
                - ORDEM DAS COLUNAS: Sempre coloque a métrica agregada ou a coluna de valor numérico (SUM, COUNT, etc.) como a ÚLTIMA coluna do SELECT.
                
                CREATE TABLE IF NOT EXISTS ESTADOS (
                    id INTEGER PRIMARY KEY,
                    uf TEXT,
                    nome TEXT
                );
                
                CREATE TABLE IF NOT EXISTS EMPRESAS (
                    id INTEGER PRIMARY KEY,
                    nome TEXT,
                    nome_fazenda TEXT,
                    ativo INTEGER
                );

                CREATE TABLE IF NOT EXISTS ROMANEIOS (
                    id INTEGER PRIMARY KEY,
                    codigo INTEGER,
                    codigo_ticket INTEGER,
                    data_romaneio TEXT,
                    tipo_movimentacao TEXT,
                    id_ticket INTEGER,
                    nome_pessoa TEXT,
                    nome_fazenda TEXT,
                    codigo_erp_produto TEXT,
                    descricao_produto TEXT,
                    quantidade REAL,
                    unidade_medida TEXT,
                    unidade_recepcao TEXT,
                    sigla_uf_veiculo TEXT,
                    status TEXT,
                    id_safra INTEGER,
                    identificacao_tipo_operacao TEXT
                );
                
                CREATE TABLE IF NOT EXISTS SAFRAS (
                    id INTEGER PRIMARY KEY,
                    descricao TEXT,
                    identificador TEXT,
                    ativo INTEGER,
                    data_plantio TEXT,
                    data_colheita TEXT
                );
                
                CREATE TABLE IF NOT EXISTS BENEFICIAMENTOS (
                    id INTEGER PRIMARY KEY,
                    ordem INTEGER,
                    data TEXT,
                    quantidadeRolinhos INTEGER,
                    situacao TEXT,
                    id_safra INTEGER,
                    nome_safra TEXT,
                    id_produtor INTEGER,
                    nome_produtor TEXT,
                    id_propriedade INTEGER,
                    nome_propriedade TEXT,
                    id_beneficiamento INTEGER,
                    nome_beneficiamento TEXT,
                    rolinhos_consumidos INTEGER             
                );
                 """

    def traduzir_para_sql(self, pergunta_usuario: str, historico: str = "") -> tuple[str, dict | None]:
        # itera sobre os modelos de ia que deixei disponivel para uso.

        prompt_com_contexto = f"""
                --- CONTEXTO DA CONVERSA RECENTE ---
                {historico if historico else "Nenhum histórico disponível."}
                ------------------------------------

                PERGUNTA DO USUÁRIO: {pergunta_usuario}
                """
        inicio = time.perf_counter()
        for modelo in self.modelos_disponiveis:

            # realiza apenas 3 tentativas, para não exceder os tokens
            for tentativa in range(3):

                try:
                    # configurações da IA para realizar a resposta
                    resposta = self.client.models.generate_content(
                        model=modelo,
                        contents=prompt_com_contexto,
                        config=types.GenerateContentConfig(
                            system_instruction=self.instrucoes_sistema,
                            temperature=0.0
                        )
                    )
                    print(f"✅ SQL gerado com sucesso pelo modelo: {modelo}")
                    tempo_s = time.perf_counter() - inicio
                    metricas = self._montar_metricas_chamada(resposta, modelo, tempo_s)
                    return resposta.text.strip(), metricas

                except Exception as e:
                    # Se atingir a cota (429), avisa no console e faz break para ir ao PRÓXIMO modelo
                    if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                        print(f"⚠️ Cota esgotada para {modelo}. Alternando modelo...")
                        break

                    # Se for instabilidade (503), aguarda e tenta novamente no mesmo modelo
                    if "503" in str(e) or "UNAVAILABLE" in str(e):
                        time.sleep(2 * (tentativa + 1))
                        continue

                    raise e

        # Só atinge esta linha se TODOS os modelos do loop falharem
        raise Exception("Todas as cotas de modelos foram excedidas ou estão indisponíveis no momento.")

    def gerar_resposta_natural(self, pergunta: str, query_sql: str, resultado_db, historico: str = "") -> tuple[
        str, dict | None]:
        # prompt com os detalhes das respostas
        prompt_resposta = f"""
        Você é um um Analista de Dados Agrícolas da Agrotis. Ao explicar os resultados extraídos da base de dados, obedeça estritamente a estas regras de comunicação:
        
        1. CONSCIÊNCIA VISUAL (DASHBOARD): O utilizador já está a visualizar os números no ecrã através de Gráficos de Barras ou Cartões de KPI. O seu papel é interpretar, e não apenas narrar os dados de forma robótica.
        2. REGRA PARA MÚLTIPLOS REGISTOS (GRÁFICOS): Se o resultado contiver várias linhas de comparação, NUNCA liste todos os itens e valores no texto. Em vez disso, forneça um breve insight analítico: destaque apenas o item com o maior valor, o menor valor, ou um padrão relevante. Indique que a comparação completa pode ser visualizada no gráfico acima.
        3. REGRA PARA REGISTO ÚNICO (KPIs): Se o resultado for um totalizador, média ou valor único, não responda de forma crua (ex: "A quantidade é X"). Formule uma resposta fluida e contextualizada com o negócio (ex: "O volume total processado pelo produtor atingiu a marca de X rolinhos.").
        4. TOM DE VOZ: Profissional, consultivo, objetivo e focado em trazer clareza para a gestão agrícola.
        
        --- CONTEXTO DA CONVERSA RECENTE ---
        {historico if historico else "Nenhum histórico disponível."}
        
        Pergunta do usuário: "{pergunta}"
        SQL executado: "{query_sql}"
        Resultado bruto do banco de dados: {resultado_db}

        Sua tarefa:
        1. Formule uma resposta clara, amigável e direta respondendo à pergunta do usuário baseada APENAS no resultado do banco.
        2. Se o resultado for vazio, [(None,)], ou 0, responda educadamente que não foram encontrados registros para esta busca.
        3. NUNCA mostre o código SQL para o usuário nesta resposta final.
        """

        inicio = time.perf_counter()

        # intera sobre os modelos que disponibilizei ao uso
        for modelo in self.modelos_disponiveis:
            # faz 3 tentativas para não exceder uso de token
            for tentativa in range(3):
                try:
                    # configurações da IA para realizar a resposta
                    resposta = self.client.models.generate_content(
                        model=modelo,
                        contents=prompt_resposta,
                        config=types.GenerateContentConfig(temperature=0.3)
                    )
                    print(f"✅ Resposta gerada com sucesso pelo modelo: {modelo}")
                    tempo_s = time.perf_counter() - inicio
                    metricas = self._montar_metricas_chamada(resposta, modelo, tempo_s)
                    return resposta.text.strip(), metricas
                except Exception as e:
                    if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                        print(f"⚠️ Cota esgotada para {modelo}. Alternando modelo...")
                        break

                    if "503" in str(e) or "UNAVAILABLE" in str(e):
                        time.sleep(2 * (tentativa + 1))
                        continue

                    raise e

        return "Não foi possível formatar a resposta no momento devido à limitação de cota dos modelos.", None

    def _montar_metricas_chamada(self, resposta, modelo: str, tempo_s: float) -> dict:

        uso_tokens = extrair_uso_tokens(resposta)
        custo_usd, custo_brl = calcular_custo(uso_tokens, modelo)

        dados = {
            "modelo_usado": modelo,
            "thinking_level": None,
            "qtd_chamadas": 1,
            **uso_tokens,
            "custo_usd": custo_usd,
            "custo_brl": custo_brl,
            "tempo_resposta_s": tempo_s
        }

        return dados
