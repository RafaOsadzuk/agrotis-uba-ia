import sqlite3 as sql

class DatabaseManager:
    """
        Responsável exclusivo pela interação com o banco de dados SQLite.
        Isola a biblioteca sqlite3 do resto da aplicação.
        """
    def __init__(self, caminho_banco: str):
        self.caminho_banco = caminho_banco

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