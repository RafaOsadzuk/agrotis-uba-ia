from google import genai
from google.genai import types
from src.config import TOkEN_IA

class AgenteIA:
    def __init__(self):
        self.client = genai.Client(api_key=TOkEN_IA)

        self.instrucoes_sistema = """
                Você é um assistente de banco de dados especializado em SQLite para o sistema agrícola Agrotis.
                Sua única função é receber uma pergunta em linguagem natural e retornar EXCLUSIVAMENTE a query SQL correspondente.
                Não inclua formatação markdown, não use blocos de código (```sql), e não explique a query. Retorne apenas o comando SQL puro.
                
                Regras de Busca:
                - Quando for filtrar por colunas de texto (como nome de produtor, fazenda ou propriedade), utilize SEMPRE a cláusula `LIKE '%termo%'` ao invés de `=`.
                - Converta tudo para letras maiúsculas usando a função `UPPER()` tanto na coluna quanto no texto da busca, garantindo que não haverá problemas com case-sensitive. Exemplo: UPPER(nome_produtor) LIKE UPPER('%Ariel%')
                
                Aqui está o schema do banco de dados:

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

    def gerar_resposta_natural(self, pergunta, query_sql, resultado_db):
        prompt_resposta = f"""
        Você é um assistente virtual de dados agrícolas da Agrotis.
        
        Pergunta do usuário: "{pergunta}"
        SQL executado: "{query_sql}"
        Resultado bruto do banco de dados: {resultado_db}
        
        Sua tarefa:
        1. Formule uma resposta clara, amigável e direta respondendo à pergunta do usuário baseada APENAS no resultado do banco.
        2. Se o resultado for vazio, [(None,)], ou 0, responda educadamente que não foram encontrados registros para esta busca.
        3. NUNCA mostre o código SQL para o usuário nesta resposta final.
        """


    def traduzir_para_sql(self, pergunta_usuario):
        resposta = self.client.models.generate_content(
            model="gemini-3.6-flash",
            contents=pergunta_usuario,
            config=types.GenerateContentConfig(
                system_instruction=self.instrucoes_sistema,
                temperature=0.0
            )
        )

        return resposta.text.strip()