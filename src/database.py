import sqlite3 as sql

class BancoDeDados:

    def __init__(self, caminho_banco="data/agrotis.db"):
        self.caminho_banco = caminho_banco

    def _conectar_banco(self):
        conn = sql.connect(self.caminho_banco)
        return conn

    def criar_tabela_estados(self):
        conn = self._conectar_banco()
        cursor = conn.cursor()

        cursor.execute('''CREATE TABLE IF NOT EXISTS ESTADOS (id INTEGER PRIMARY KEY, uf TEXT, nome TEXT)''')
        conn.commit()
        conn.close()

    def salvar_estados(self, lista_estados):
        self.criar_tabela_estados()
        conn = self._conectar_banco()
        cursor = conn.cursor()

        inserir_estados = [(item['id'], item['uf'], item['nome']) for item in lista_estados]

        query = '''INSERT OR REPLACE INTO ESTADOS (id, uf, nome) VALUES (?, ?, ?) '''
        cursor.executemany(query, inserir_estados)

        conn.commit()
        conn.close()
