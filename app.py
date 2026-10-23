from src.agent import AgenteIA
from src.dashboard import Dashboard
import streamlit as st
import sqlite3 as sql


class Main:
    def __init__(self, titulo):
        self.agente = AgenteIA()
        self.caminho_banco = "data/teste.db"
        self.titulo = titulo
        self.dashboard = Dashboard()

    def renderizar(self):
        #cabeçalho da interface
        st.title(self.titulo)
        st.write("Gestão inteligente e análise de dados para o seu negócio agrícola")

        # Inicializa a memória de mensagens na sessão do usuário (se ainda não existir)
        if "messages" not in st.session_state:
            st.session_state.messages = []

        # REDESENHO DO HISTÓRICO
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

            # Se a mensagem antiga tiver dados, redesenha o dashboard
            if msg.get("resultado_bruto") and msg.get("colunas"):
                self.dashboard.exibir(msg["resultado_bruto"], msg["colunas"])

            # Se a mensagem antiga tiver SQL, redesenha o expansor
            if msg.get("query_sql") and msg.get("query_sql") != "SEM_SQL":
                with st.expander("Ver SQL executado"):
                    st.code(msg["query_sql"], language="sql")

        # CAPTURA DE NOVA PERGUNTA
        if prompt := st.chat_input("Digite sua pergunta"):

            # 1. Salva e mostra a pergunta do usuário
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.write(prompt)

            # 2. Inicia o bloco de resposta do assistente com animação de carregamento
            with st.chat_message("assistant"):
                with st.spinner("Buscando os dados..."):
                    try:
                        # traduz a query para SQL pela IA do Gemini.
                        query_sql = self.agente.traduzir_para_sql(prompt)

                        # Se não for uma pergunta de banco de dados (bate-papo normal)
                        if query_sql == "SEM_SQL" or not query_sql:
                            resposta_final = "Olá! Como posso ajudar na análise dos seus dados agrícolas hoje?"
                            st.write(resposta_final)

                        # Se for uma pergunta analítica, acessa o banco
                        else:
                            # conecta ao banco de dados
                            conexao = sql.connect(self.caminho_banco)
                            cursor = conexao.cursor()
                            # executa a query no banco
                            cursor.execute(query_sql)
                            resultado_bruto = cursor.fetchall()

                            #construindo dashboards ou KPIs caso necessário.
                            colunas = [desc[0] for desc in cursor.description] if cursor.description else []

                            self.dashboard.exibir(resultado_bruto, colunas)

                            conexao.close()

                            # gera a resposta explicativa para o usuário

                            resposta_final = self.agente.gerar_resposta_natural(
                                pergunta=prompt,
                                query_sql=query_sql,
                                resultado_db=resultado_bruto,
                            )

                            if not resposta_final:
                                resposta_final = "Não foi possível processar a resposta."

                            # exibe resposta explicativa
                            st.write(resposta_final)

                            with st.expander("Ver SQL executado"):
                                st.code(query_sql, language="sql")

                    except Exception as e:
                        resposta_final = (
                            f"Ocorreu um erro ao processar sua consulta: {e}"
                        )
                        st.error(resposta_final)

                # Guarda a resposta e todas as variáveis na memória do Streamlit
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": resposta_final,
                    # Usa get() do dicionário locals() para não quebrar caso dê erro antes do SQL
                    "resultado_bruto": locals().get("resultado_bruto"),
                    "colunas": locals().get("colunas"),
                    "query_sql": locals().get("query_sql")
                })

if __name__ == "__main__":
    app = Main("🌱 Agrotis FARM IA")
    app.renderizar()