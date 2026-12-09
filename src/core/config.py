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