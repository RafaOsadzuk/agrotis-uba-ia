import os
from dotenv import load_dotenv

# Carrega as variáveis do ficheiro .env oculto
load_dotenv()

# Cria as constantes que as outras classes vão importar
TOKEN = os.getenv("AGROTIS_TOKEN")
URL_BASE = os.getenv("AGROTIS_URL")
TOkEN_IA = os.getenv("GEMINI_API_KEY")

caminho_banco = 'data/teste.db'