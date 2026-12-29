import sqlite3 as sql
from datetime import datetime, timezone, timedelta
from pathlib import Path


class DatabaseManager:
    """
        Responsável exclusivo pela interação com o banco de dados SQLite.
        Isola a biblioteca sqlite3 do resto da aplicação.
        """
    def __init__(self, caminho_banco: str):
        self.caminho_banco = caminho_banco

    def _conectar_banco(self):
        Path(self.caminho_banco).parent.mkdir(parents=True, exist_ok=True)
        return sql.connect(self.caminho_banco)


    def executar_query(self, query_sql: str) -> tuple:
        """
        Executa a instrução SQL e retorna os dados brutos e os nomes das colunas.
        Garante o fecho da conexão independentemente de erros.
        """
        conexao = sql.connect(self.caminho_banco)
        try:
            cursor = conexao.cursor()
            cursor.execute(query_sql)

            resultado_bruto = cursor.fetchall()
            colunas = [desc[0] for desc in cursor.description] if cursor.description else []

            return resultado_bruto, colunas

        except sql.Error as e:
            # Pode registar o erro num ficheiro de log aqui no futuro
            raise Exception(f"Erro na execução do SQL: {e}")

        finally:
            conexao.close()

    def obter_ultimo_id(self, nome_tabela):
        conexao = sql.connect(self.caminho_banco)
        cursor = conexao.cursor()
        query_sql = f"""SELECT MAX(id) FROM {nome_tabela}"""

        try:

            cursor.execute(query_sql)
            query_ultimo_id = cursor.fetchone()

            if query_ultimo_id and query_ultimo_id[0] is not None:
                return query_ultimo_id[0]

            return 0

        except sql.Error as e:
            print(f'Erro ao consultar o último ID: {e}')
            return 0

        finally:
            cursor.close()
            conexao.close()

    def criar_tabelas(self):
        # conecta no banco criado
        conn = self._conectar_banco()
        cursor = conn.cursor()

        # cria as tabelas do banco
        schema_sql = """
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
                
                CREATE TABLE IF NOT EXISTS TELEMETRIA_IA (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    data_hora TEXT,
                    id_sessao TEXT,
                    modelo_usado TEXT,
                    thinking_level TEXT,
                    complexidade TEXT,
                    qtd_chamadas INTEGER,
                    tokens_entrada INTEGER,
                    tokens_cache INTEGER,
                    tokens_saida INTEGER,
                    tokens_thinking INTEGER,
                    tokens_total INTEGER,
                    linhas_retornadas_sql INTEGER,
                    custo_usd REAL,
                    custo_brl REAL,
                    tempo_resposta_s REAL,
                    tempo_manual_uba_s REAL
                );
                """

        # executa e commita a criação das tabelas.
        cursor.executescript(schema_sql)
        conn.commit()
        # fecha conexao
        conn.close()

    def salvar_dados(self, lista_estados=None, lista_romaneios=None, lista_safras=None, lista_beneficiamentos=None,
                     lista_empresas=None):
        conn = self._conectar_banco()
        cursor = conn.cursor()
        # padronização de datas
        fmt_data = lambda v: v[:10] if v else None
        # inicia execução de inserts nas tabelas para alimentar.
        # 1. ESTADOS
        if lista_estados:
            inserir_estados = [
                (
                    item.get('id'),
                    item.get('uf'),
                    item.get('nome')
                )
                for item in lista_estados
            ]
            query_estados = '''INSERT OR REPLACE INTO ESTADOS (id, uf, nome) VALUES (?, ?, ?) '''
            cursor.executemany(query_estados, inserir_estados)

        # 2. EMPRESAS

        if lista_empresas:
            inserir_empresas = [
                (
                    item.get('id'),
                    item.get('nome'),
                    item.get('nomeCurto'),
                    1 if item.get('ativo') else 0
                )
                for item in lista_empresas
            ]
            query_empresas = '''INSERT OR REPLACE INTO EMPRESAS (id, nome, nome_fazenda, ativo) VALUES (?, ?, ?, ?)'''
            cursor.executemany(query_empresas, inserir_empresas)

        # 3. ROMANEIOS
        if lista_romaneios:
            inserir_romaneios = [
                (
                    item.get('id'),
                    item.get('codigo'),
                    item.get('codigoTicket'),
                    fmt_data(item.get('dataRomaneio')),
                    item.get('tipoMovimentacao'),
                    item.get('idTicket'),
                    item.get('nomePessoa'),
                    # Captura o nome da fazenda no objeto aninhado pessoa
                    (item.get('pessoa') or {}).get('nomeCurto'),
                    item.get('codigoErpProduto'),
                    item.get('descricaoProduto'),
                    item.get('quantidade'),
                    item.get('simboloUnidadeMedidaProduto'),
                    item.get('identificacaoUnidadeRecepcao'),
                    # Captura a UF do veículo no objeto aninhado ticket -> veiculo
                    ((item.get('ticket') or {}).get('veiculo') or {}).get('siglaUf'),
                    item.get('status'),
                    item.get('idSafra'),
                    item.get('identificacaoTipoOperacao')
                )
                for item in lista_romaneios
            ]

            query_romaneios = '''
                        INSERT OR REPLACE INTO romaneios (id, codigo,
                        codigo_ticket, data_romaneio, tipo_movimentacao, id_ticket, nome_pessoa, nome_fazenda, codigo_erp_produto,
                        descricao_produto, quantidade, unidade_medida, unidade_recepcao, sigla_uf_veiculo, status,
                        id_safra, identificacao_tipo_operacao
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    '''
            cursor.executemany(query_romaneios, inserir_romaneios)

        # 4. SAFRAS
        if lista_safras:
            inserir_safras = [
                (
                    item.get('id'),
                    item.get('descricao'),
                    item.get('identificador'),
                    1 if item.get('ativo') else 0,  # Converte o boolean True/False para 1/0 no SQLite
                    fmt_data(item.get('dataPlantio')),
                    fmt_data(item.get('dataColheita')),
                )
                for item in lista_safras
            ]
            query_safras = '''
                        INSERT OR REPLACE INTO safras (
                        id, descricao, identificador, ativo, data_plantio, data_colheita
                        ) VALUES (?, ?, ?, ?, ?, ?)
                    '''
            cursor.executemany(query_safras, inserir_safras)

        # 5. BENEFICIAMENTOS

        if lista_beneficiamentos:
            inserir_beneficiamentos = []
            for item in lista_beneficiamentos:
                props = item.get("propriedades") or []
                primeira_propriedade = props[0] if len(props) > 0 else {}
                inserir_beneficiamentos.append((
                    item.get('id'),
                    item.get('codigo'),
                    fmt_data(item.get('data')),
                    item.get('quantidadeRolinhos'),
                    item.get('situacao'),
                    # Safra
                    (item.get('safra') or {}).get('id'),
                    (item.get('safra') or {}).get('identificador'),
                    # Produtor
                    (item.get('produtor') or {}).get('id'),
                    (item.get('produtor') or {}).get('nome'),
                    # propriedade
                    primeira_propriedade.get('id'),
                    primeira_propriedade.get('nome'),
                    # unidadebeneficiadora
                    (item.get('unidadeBeneficiadora') or {}).get('id'),
                    (item.get('unidadeBeneficiadora') or {}).get('nome'),
                    item.get('quantidadeRolinhosConsumidos')
                ))

            query_beneficiamentos = '''
                INSERT OR REPLACE INTO beneficiamentos (id, ordem, data, quantidadeRolinhos, situacao,
                id_safra, nome_safra, id_produtor, nome_produtor, id_propriedade , nome_propriedade, id_beneficiamento, nome_beneficiamento,
                rolinhos_consumidos) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                '''
            cursor.executemany(query_beneficiamentos, inserir_beneficiamentos)

        conn.commit()
        conn.close()

    def registrar_telemetria(self, dados):
        data_atual = dados.get("data_hora")

        if not data_atual:
            fuso = timezone(timedelta(hours=-3))
            data_atual = datetime.now(fuso).strftime("%Y-%m-%d %H:%M:%S")

        query_telemetria = '''INSERT INTO TELEMETRIA_IA (data_hora,
                    id_sessao,
                    modelo_usado,
                    thinking_level,
                    complexidade,
                    qtd_chamadas,
                    tokens_entrada,
                    tokens_cache,
                    tokens_saida,
                    tokens_thinking,
                    tokens_total,
                    linhas_retornadas_sql,
                    custo_usd,
                    custo_brl,
                    tempo_resposta_s,
                    tempo_manual_uba_s) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)'''

        valores = (
            data_atual,
            dados.get("id_sessao") or "",
            dados.get("modelo_usado") or "desconhecido",
            dados.get("thinking_level"),
            dados.get("complexidade") or "nao_classificada",
            dados.get("qtd_chamadas") or 0,
            dados.get("tokens_entrada") or 0,
            dados.get("tokens_cache") or 0,
            dados.get("tokens_saida") or 0,
            dados.get("tokens_thinking") or 0,
            dados.get("tokens_total") or 0,
            dados.get("linhas_retornadas_sql") or 0,
            dados.get("custo_usd") or 0.0,
            dados.get("custo_brl") or 0.0,
            dados.get("tempo_resposta_s") or 0.0,
            dados.get("tempo_manual_uba_s"),
        )

        conn = self._conectar_banco()
        cursor = conn.cursor()

        cursor.execute(query_telemetria, valores)

        try:
            conn.commit()
        finally:
            conn.close()