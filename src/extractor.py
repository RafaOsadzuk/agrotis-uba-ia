import time
import requests
from src.config import TOKEN, URL_BASE

class ExtratorAgrotis:
    def __init__(self):
        self.URL_BASE = URL_BASE
        self.headers = {
            'X-AUTH-TOKEN': TOKEN,
            'Content-Type': 'application/json'
        }

        self.atraso_requisicao = 0.25

    def requisicao(self, endpoint, parametros=None):
        url_completa = f"{self.URL_BASE}/{endpoint}"

        time.sleep(self.atraso_requisicao)

        resposta = requests.get(url_completa, headers=self.headers)