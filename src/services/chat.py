import streamlit as st
import uuid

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
                    "fixado": False,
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
        novo_id = f"chat_{uuid.uuid4().hex[:8]}"
        st.session_state[self.chave_chats][novo_id] = {
            "fixado": False,
            "titulo": "Nova Análise",
            "mensagens": []
        }
        st.session_state[self.chave_atual] = novo_id

    def selecionar_chat(self, chat_id: str):
        if chat_id in st.session_state[self.chave_chats]:
            st.session_state[self.chave_atual]= chat_id

    def listar_chats(self):
       chats = st.session_state[self.chave_chats]
       return dict(sorted(chats.items(), key=lambda item: item[1].get("fixado", False), reverse=True)) # lista os chats ordenados e retorna os fixados primeiro, depois os não fixados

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

    def alterar_fixar_chat(self, chat_id: str):
        chats = st.session_state[self.chave_chats]
        if chat_id in st.session_state[self.chave_chats]:
            chats[chat_id]["fixado"] = not chats[chat_id].get("fixado", False)

    def renomear_chat(self, chat_id: str, novo_titulo: str):
        if not novo_titulo:
            return

        titulo_limpo = novo_titulo.strip()

        if not titulo_limpo:
            return

        chats = st.session_state[self.chave_chats]
        if chat_id in chats:
            chats[chat_id]["titulo"] = titulo_limpo

    def excluir_chat(self, chat_id: str):

        #regra para exclusão permanente do chat
        chats = st.session_state[self.chave_chats]
        if chat_id in chats:
            del chats[chat_id]
        # fallback 1: se não existir nenhum chat, chama o metodo de criar um novo chat na mesma hora
        if not chats:
            self.criar_novo_chat()

        # fallback 2: se estiver na tela do chat que vai apagar, ele joga para o primeiro chat da lista
        else:
            if chat_id == st.session_state[self.chave_atual]:
                st.session_state[self.chave_atual] = next(iter(chats))

