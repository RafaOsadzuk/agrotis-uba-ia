import streamlit as st

class ChatManager:
    """
        Serviço responsável por gerenciar a memória de mensagens da sessão,
        isolar o st.session_state da presentation e formatar o histórico para o Gemini.
    """
    def __init__(self, chave_sessao: str = "messages"):
        self.chave_sessao = chave_sessao

    def inicializar_sessao(self):
        if self.chave_sessao not in st.session_state:
            st.session_state[self.chave_sessao] = []

    def obter_mensagens(self) -> list:
        return st.session_state.get(self.chave_sessao, [])

    def adicionar_mensagem(self, role: str, content: str, resultado_bruto=None, colunas=None, query_sql=None):

        mensagem = {
            "role": role,
            "content": content,
            "resultado_bruto": resultado_bruto,
            "colunas": colunas,
            "query_sql": query_sql
        }
        st.session_state[self.chave_sessao].append(mensagem)

    def obter_contexto_recente(self, limite: int = 4) -> str:

        mensagens = self.obter_mensagens()
        historico_recente = mensagens[-limite:] if mensagens else []

        texto_contexto = ""

        for msg in historico_recente:
            papel = "Usuário" if msg["role"] == "user" else "assistant"
            conteudo = msg.get("content", "")
            if conteudo:
                texto_contexto += f" {papel}: {conteudo}\n"

        return texto_contexto