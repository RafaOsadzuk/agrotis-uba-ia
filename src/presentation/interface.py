import streamlit as st
from src.services.agent import AgenteIA
from src.presentation.dashboard import Dashboard
from src.services.chat import ChatManager
from src.infra.database import DatabaseManager
from src.core.config import caminho_banco

class Interface:
    def __init__(self, titulo: str):
        self.titulo = titulo

        self.agente = AgenteIA()
        self.dashboard = Dashboard()
        self.chat = ChatManager()
        self.db = DatabaseManager(caminho_banco)

    def renderizar(self):
        """Metodo principal: Orquestra a ordem de execução da tela."""
        self._renderizar_cabecalho()
        self.chat.inicializar_sessao()
        self._renderizar_sidebar()
        self._renderizar_historico()
        self._capturar_e_processar_input()

    def _renderizar_cabecalho(self):
        st.title(self.titulo)
        st.write("Gestão inteligente e análise de dados para o seu negócio agrícola")

    def _renderizar_sidebar(self):
        with st.sidebar:
            if st.button("Iniciar Novo Chat", use_container_width=True):
                self.chat.criar_novo_chat()
                st.rerun()

            st.divider()

            chat_ativo = self.chat.obter_chat_atual()
            for chat_id, dados in self.chat.listar_chats().items():
                with st.container(key=f"row_{chat_id}"):
                    col_chat, col_menu = st.columns([0.76, 0.24], gap="small", vertical_alignment="center")

                    with col_chat:

                        titulo_fixo = dados.get("fixado")
                        prefixo = " 📌" if titulo_fixo else ""
                        titulo_botao = f"{dados.get('titulo', 'Sem título')}{prefixo}"
                        tipo_botao = "primary" if chat_id == chat_ativo else "secondary"

                        if st.button(titulo_botao, key=f"btn_{chat_id}", type=tipo_botao, use_container_width=True):
                            self.chat.selecionar_chat(chat_id)
                            st.rerun()

                    with col_menu:
                        with st.popover("", icon=":material/more_vert:" ,use_container_width=True):
                            texto_pin = "Desafixar" if titulo_fixo else "📌 Fixar"
                            if st.button(texto_pin, key=f"pin_{chat_id}", use_container_width=True):
                                self.chat.alterar_fixar_chat(chat_id)
                                st.rerun()

                            renomear = st.text_input("Renomear", value=dados.get("titulo", ""), key=f"input_{chat_id}")
                            if st.button("Salvar", key=f"save_{chat_id}", use_container_width=True):
                                self.chat.renomear_chat(chat_id, renomear)
                                st.rerun()

                            st.divider()
                            if st.button("Excluir", key=f"del_{chat_id}", use_container_width=True):
                                self.chat.excluir_chat(chat_id)
                                st.rerun()

    def _renderizar_historico(self):
        # REDESENHO DO HISTÓRICO
        print(st.write("Mensagens na sessão:", len(self.chat.obter_mensagens())))
        for msg in self.chat.obter_mensagens():
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

            resultado = msg.get("resultado_bruto")
            colunas = msg.get("colunas")

            # VALIDAÇÃO BLINDADA: Só repassa para Pandas se forem listas reais
            if isinstance(resultado, list) and isinstance(colunas, list):
                self.dashboard.exibir(resultado, colunas)

            query = msg.get("query_sql")
            if isinstance(query, str) and query != "SEM_SQL":
                with st.expander("Ver SQL executado"):
                    st.code(query, language="sql")

    def _capturar_e_processar_input(self):
        # CAPTURA DE NOVA PERGUNTA
        if prompt := st.chat_input("Digite sua pergunta"):
            # 1. Salva e mostra a pergunta do usuário
            self.chat.adicionar_mensagem(role="user", content=prompt)
            with st.chat_message("user"):
                st.write(prompt)

            with st.chat_message("assistant"):
                self._processar_resposta_assistente(prompt)

    def _processar_resposta_assistente(self, prompt):
        contexto = self.chat.obter_contexto_recente()
        query_sql = None
        resultado_bruto = None
        colunas = None

        with st.spinner("Buscando os dados..."):
            try:
                query_sql = self.agente.traduzir_para_sql(prompt, contexto)

                if query_sql == "SEM_SQL" or not query_sql:
                    resposta_final = self.agente.gerar_resposta_natural(
                        pergunta=prompt,
                        query_sql="Nenhum comando executado.",
                        resultado_db="O usuário fez uma pergunta conversacional ou pediu uma ação sem dados novos.",
                        historico=contexto
                    )
                    st.write(resposta_final)
                else:
                    # 3. Execução da query na camada de infraestrutura
                    resultado_bruto, colunas = self.db.executar_query(query_sql)

                    # 4. Renderização do gráfico/KPI na UI
                    self.dashboard.exibir(resultado_bruto, colunas)

                    # CORREÇÃO 2: Limita as linhas para não sobrecarregar a memória do Gemini e causar falhas
                    if resultado_bruto and colunas:
                        amostra = resultado_bruto[:10]  # Pega no máximo 10 registos para a IA ler
                        resultado_legivel = [dict(zip(colunas, linha)) for linha in amostra]
                        if len(resultado_bruto) > 10:
                            resultado_legivel.append(
                                {"Nota": f"E mais {len(resultado_bruto) - 10} registros omitidos..."})
                    else:
                        resultado_legivel = "A consulta retornou vazia. Nenhum dado encontrado."

                    # Geração da resposta explicativa
                    resposta_final = self.agente.gerar_resposta_natural(
                        pergunta=prompt,
                        query_sql=query_sql,
                        resultado_db=resultado_legivel,
                        historico=contexto
                    )

                    if not resposta_final:
                        resposta_final = "A consulta foi concluída. Verifique os resultados apresentados."

                    st.write(resposta_final)

                    with st.expander("Ver SQL executado"):
                        st.code(query_sql, language="sql")

            except Exception as e:
                resposta_final = (
                    f"Ocorreu um erro ao processar sua consulta: {e}"
                    )
                st.error(resposta_final)

        self.chat.adicionar_mensagem(
            role="assistant",
            content=resposta_final,
            resultado_bruto=resultado_bruto,
            colunas=colunas,
            query_sql=query_sql
        )