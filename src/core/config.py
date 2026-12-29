import os
import streamlit as st
from dotenv import load_dotenv
# Carrega as variáveis do ficheiro .env oculto
load_dotenv()

try:
    for chave, valor in st.secrets.items():
        if isinstance(valor, (str, int, float, bool)):
            os.environ.setdefault(chave, str(valor))
except Exception:
    pass

# Cria as constantes que as outras classes vão importar
TOKEN = os.getenv("AGROTIS_TOKEN")
URL_BASE = os.getenv("AGROTIS_URL")
TOkEN_IA = os.getenv("GEMINI_API_KEY")

caminho_banco = 'data/teste.db'


GEMINI_MODEL_PRECOS: dict[str, dict[str, float]] = {
    "gemini-3.1-flash-lite": {
        "entrada": 0.25,
        "saida": 1.50,
        "cache": 0.025,
    },
    "gemini-3.5-flash-lite": {
        "entrada": 0.30,
        "saida": 2.50,
        "cache": 0.03,
    },

    "gemini-3.6-flash": {
        "entrada": 1.50,
        "saida": 7.50,
        "cache": 0.15,
    },

    # Tarifa promocional válida até 31/12/2026 (passa para 1.50 / 7.50 / 0.15 em 01/01/2027)
    "gemini-3.8-flash": {
        "entrada": 0.75,
        "saida": 3.75,
        "cache": 0.075,
    },
    "gemini-4-hydrogen": {
        "entrada": 1.50,
        "saida": 7.50,
        "cache": 0.15,
    },
}

COTACAO_USD_BRL: float = 5.6752