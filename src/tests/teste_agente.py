import sqlite3 as sql
from src.services.agent import AgenteIA

def teste_agente():

    agente = AgenteIA()

    pergunta = "Qual foi a soma total de quantidade Rolinhos para o produtor Ariel Horovitz na safra 25/26??"
    print(f"👤 Usuário: '{pergunta}'\n")

    query_gerada = agente.traduzir_para_sql(pergunta)
    print(f"🤖 SQL Gerado pela IA:\n{query_gerada}\n")

    try:
        print("💾 Executando no banco de dados...")
        conexao = sql.connect("../../data/teste.db")
        cursor = conexao.cursor()

        cursor.execute(query_gerada)
        resultado = cursor.fetchall()

        print(f"✅ Resultado bruto devolvido pelo banco: {resultado}")
        conexao.close()

    except Exception as e:
        print(f"❌ Erro na execução do SQL: {e}")

if __name__ == "__main__":
    teste_agente()