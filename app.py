from datetime import datetime, timezone, timedelta
import streamlit as st
from src.presentation.interface import Interface
from src.infra.sync_job import Sincronizador

@st.cache_resource(ttl=86400, show_spinner="Sincronizando dados com a Agrotis...")
def inicializar_banco_nuvem() -> str:
    sincronizador = Sincronizador()
    sincronizador.sincronizar_tudo()

    fuso_brasilia = timezone(timedelta(hours=-3))
    agora = datetime.now(fuso_brasilia)
    return agora.strftime("%d/%m/%Y às %H:%M")

class Main:
    def __init__(self, titulo):
        self.titulo = titulo
        # Passa o título para a Interface e delega a ela todas as responsabilidades
        self.tela = Interface(self.titulo)



    inicializar_banco_nuvem()
if __name__ == "__main__":
    ultima_atualizacao = inicializar_banco_nuvem()
    app = Main("🌱 Agrotis FARM IA")
    app.tela.renderizar()