import sqlite3 as sql

class BancoDeDados:

    def __init__(self, caminho_banco="data/agrotis.db"):
        self.caminho_banco = caminho_banco

    def _conectar_banco(self):
        conn = sql.connect(self.caminho_banco)
        return conn

    def criar_tabelas(self):
        conn = self._conectar_banco()
        cursor = conn.cursor()

        schema_sql = """
                CREATE TABLE IF NOT EXISTS estados (
                    id INTEGER PRIMARY KEY,
                    uf TEXT,
                    nome TEXT
                );

                CREATE TABLE IF NOT EXISTS romaneios (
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
                
                CREATE TABLE IF NOT EXISTS safras (
                     id INTEGER PRIMARY KEY,
                    descricao TEXT,
                    identificador TEXT,
                    ativo INTEGER,
                    data_plantio TEXT,
                    data_colheita TEXT
                );
                """
        cursor.executescript(schema_sql)
        conn.commit()
        conn.close()

    def salvar_dados(self, lista_estados=None, lista_romaneios=None, lista_safras=None, lista_beneficiamentos=None):
        conn = self._conectar_banco()
        cursor = conn.cursor()

        inserir_estados = [(item.get['id'],
                            item.get['uf'],
                            item.get['nome'])
                           for item in lista_estados]
        inserir_romaneios = [
            (
                item.get('id'),
                item.get('codigo'),
                item.get('codigoTicket'),
                item.get('dataRomaneio'),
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
        inserir_safras = [
            (
                item.get('id'),
                item.get('descricao'),
                item.get('identificador'),
                1 if item.get('ativo') else 0,  # Converte o boolean True/False para 1/0 no SQLite
                item.get('dataPlantio'),
                item.get('dataColheita')
            )
            for item in lista_safras
        ]
        query_estados = '''INSERT OR REPLACE INTO ESTADOS (id, uf, nome) VALUES (?, ?, ?) '''

        query_romaneios = '''
            INSERT OR REPLACE INTO romaneios (
            id, codigo, data_romaneio, tipo_movimentacao, id_ticket,
            nome_pessoa, codigo_erp_produto, descricao_produto,
            quantidade, status, id_safra, identificacao_tipo_operacao
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''

        query_safras = '''
            INSERT OR REPLACE INTO safras (
            id, descricao, identificador, ativo, data_plantio, data_colheita
            ) VALUES (?, ?, ?, ?, ?, ?)
        '''
        cursor.executemany(query_estados, inserir_estados)
        cursor.executemany(query_romaneios, inserir_romaneios)
        cursor.executemany(query_safras, inserir_safras)
        conn.commit()
        conn.close()

