import streamlit as st
from src.services.agent import AgenteIA
from src.presentation.dashboard import Dashboard
from src.services.chat import ChatManager
from src.infra.database import DatabaseManager
from src.core.config import caminho_banco
from src.services.telemetria import consolidar_metricas
import logging
import time

def configurar_logger() -> logging.Logger:
    logger = logging.getLogger("agrotis_farm_ia")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


logger = configurar_logger()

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
        id_sessao = str(self.chat.obter_chat_atual() or "sem-sessao")
        metricas_sql = None
        metricas_resposta = None
        linhas_retornadas_sql = 0
        tempo_sqlite_s = 0.0

        inicio = time.perf_counter()
        logger.info(f"inicio da pergunta na sessão: {id_sessao}, tamanho da pergunta: {len(prompt)}")

        with st.spinner("Buscando os dados..."):
            try:
                query_sql, metricas_sql = self.agente.traduzir_para_sql(prompt, contexto)

                if metricas_sql:
                    logger.info(
                        f"Etapa 1 (SQL) | Modelo: {metricas_sql.get('modelo_usado')} | "
                        f"Tempo: {(metricas_sql.get('tempo_resposta_s') or 0.0):.3f}s | "
                        f"Tokens: {metricas_sql.get('tokens_total')}"
                    )
                else:
                    logger.warning("Etapa 1 (SQL): Métricas vieram vazias (None).")

                if not query_sql or query_sql.strip().upper() == "SEM_SQL":
                    resposta_final, metricas_resposta = self.agente.gerar_resposta_natural(
                        pergunta=prompt,
                        query_sql="Nenhum comando executado.",
                        resultado_db="O usuário fez uma pergunta conversacional ou pediu uma ação sem dados novos.",
                        historico=contexto
                    )
                    if metricas_resposta:
                        logger.info(
                            f"Etapa 2 (SEM_SQL) | Modelo: {metricas_resposta.get('modelo_usado')} | "
                            f"Tempo: {(metricas_resposta.get('tempo_resposta_s') or 0.0):.3f}s | "
                            f"Tokens: {metricas_resposta.get('tokens_total')}"
                        )
                    else:
                        logger.warning("Etapa 2 (SEM_SQL): Métricas vieram vazias (None).")

                    st.write(resposta_final)
                else:
                    # 3. Execução da query na camada de infraestrutura
                    inicio_sql = time.perf_counter()
                    resultado_bruto, colunas = self.db.executar_query(query_sql)
                    tempo_sqlite_s = time.perf_counter() - inicio_sql

                    linhas_retornadas_sql = len(resultado_bruto) if isinstance(resultado_bruto, list) else 0
                    logger.info(
                        f"SQLite concluído | sessao={id_sessao} | "
                        f"tempo={tempo_sqlite_s:.4f}s | linhas={linhas_retornadas_sql}"
                    )

                    # 4. Renderização do gráfico/KPI na UI
                    self.dashboard.exibir(resultado_bruto, colunas)

                   # Limita as linhas para não sobrecarregar a memória do Gemini e causar falhas
                    if resultado_bruto and colunas:
                        amostra = resultado_bruto[:10]  # Pega no máximo 10 registos para a IA ler
                        resultado_legivel = [dict(zip(colunas, linha)) for linha in amostra]
                        if len(resultado_bruto) > 10:
                            resultado_legivel.append(
                                {"Nota": f"E mais {len(resultado_bruto) - 10} registros omitidos..."})
                    else:
                        resultado_legivel = "A consulta retornou vazia. Nenhum dado encontrado."

                    # Geração da resposta explicativa
                    resposta_final, metricas_resposta = self.agente.gerar_resposta_natural(
                        pergunta=prompt,
                        query_sql=query_sql,
                        resultado_db=resultado_legivel,
                        historico=contexto
                    )

                    if metricas_resposta:
                        logger.info(
                            f"Etapa 2 (Resposta) | Modelo: {metricas_resposta.get('modelo_usado')} | "
                            f"Tempo: {(metricas_resposta.get('tempo_resposta_s') or 0.0):.3f}s | "
                            f"Tokens: {metricas_resposta.get('tokens_total')}"
                        )
                    else:
                        logger.warning("Etapa 2 (Resposta): Métricas vieram vazias (None).")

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
                logger.exception(f"Erro ao processar turno | sessao={id_sessao}")


            finally:

                if metricas_sql is not None:
                    tempo_total_s = time.perf_counter() - inicio
                    self._registrar_telemetria_turno(
                        id_sessao=id_sessao,
                        metricas_sql=metricas_sql,
                        metricas_resposta=metricas_resposta,
                        query_sql=query_sql or "",
                        linhas_retornadas_sql=linhas_retornadas_sql,
                        tempo_total_s=tempo_total_s,
                        tempo_sqlite_s=tempo_sqlite_s,

                    )
        self.chat.adicionar_mensagem(
            role="assistant",
            content=resposta_final,
            resultado_bruto=resultado_bruto,
            colunas=colunas,
            query_sql=query_sql
        )

    def _registrar_telemetria_turno(self, id_sessao: str, metricas_sql: dict | None, metricas_resposta: dict | None, query_sql: str, linhas_retornadas_sql: int,
                                    tempo_total_s: float, tempo_sqlite_s: float):
        try:
            dados = consolidar_metricas(id_sessao=id_sessao, metricas_sql=metricas_sql, metricas_resposta=metricas_resposta, query_sql=query_sql or "",
                                        linhas_retornadas_sql=linhas_retornadas_sql, tempo_total_s=tempo_total_s)

            self.db.registrar_telemetria(dados)

            logger.info(
                f"Telemetria | sessao={dados['id_sessao']} | "
                f"modelo={dados['modelo_usado']} | "
                f"complexidade={dados['complexidade']} | "
                f"chamadas={dados['qtd_chamadas']} | "
                f"tokens_in={dados['tokens_entrada']} | "
                f"tokens_cache={dados['tokens_cache']} | "
                f"tokens_out={dados['tokens_saida']} | "
                f"tokens_think={dados['tokens_thinking']} | "
                f"tokens_total={dados['tokens_total']} | "
                f"linhas_sql={dados['linhas_retornadas_sql']} | "
                f"tempo_total={dados['tempo_resposta_s']:.3f}s | "
                f"tempo_sqlite={tempo_sqlite_s:.3f}s | "
                f"custo_usd=${dados['custo_usd']:.6f} | "
                f"custo_brl=R${dados['custo_brl']:.5f}"
            )

        except Exception:
            logger.exception("Falha ao registrar telemetria.")
