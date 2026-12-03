import streamlit as st

class ChatManager:
    """
        Serviço responsável por gerenciar a memória de mensagens da sessão,
        isolar o st.session_state da presentation e formatar o histórico para o Gemini.
    """
    def __init__(self, chave_chats = "chats", chave_atual = "chat_atual"):
        self.chave_chats = chave_chats
        self.chave_atual = chave_atual

    def inicializar_sessao(self):
        if self.chave_chats not in st.session_state:
            st.session_state[self.chave_chats] = {
                "chat_1": {
                    "titulo": "Nova Análise",
                    "mensagens": []
                }
            }

        if self.chave_atual not in st.session_state:
            st.session_state[self.chave_atual] = "chat_1"

    def obter_mensagens(self) -> list:
        chat_atual = st.session_state[self.chave_atual] # descobre o identificador (ID ou nome) do chat ativo.
        return st.session_state[self.chave_chats][chat_atual]["mensagens"] # acessa o dicionario que guarda os chats entra no chat encontrado e retorna a lista de mensages dele

    def adicionar_mensagem(self, role: str, content: str, resultado_bruto=None, colunas=None, query_sql=None):
        chat_atual = st.session_state[self.chave_atual]
        sessao_ativa = st.session_state[self.chave_chats][chat_atual]

        if role == "user" and len(sessao_ativa["mensagens"]) == 0:
            texto_limpo = " ".join(content.split())
            sessao_ativa["titulo"] = (
                f"{texto_limpo[:30]}..." if len(texto_limpo) > 30 else texto_limpo
            )

        mensagem = {
            "role": role,
            "content": content,
            "resultado_bruto": resultado_bruto,
            "colunas": colunas,
            "query_sql": query_sql
        }
        sessao_ativa["mensagens"].append(mensagem)

    def criar_novo_chat(self):
        novo_id = f"chat_{len(st.session_state[self.chave_chats]) + 1}"
        st.session_state[self.chave_chats][novo_id] = {
            "titulo": "Nova Análise",
            "mensagens": []
        }
        st.session_state[self.chave_atual] = novo_id

    def selecionar_chat(self, chat_id: str):
        if chat_id in st.session_state[self.chave_chats]:
            st.session_state[self.chave_atual]= chat_id

    def listar_chats(self) -> dict:
        return st.session_state[self.chave_chats]

    def obter_chat_atual(self) -> str:
        return st.session_state[self.chave_atual]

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