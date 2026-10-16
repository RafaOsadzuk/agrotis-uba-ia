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
        url_completa = f"{self.URL_BASE}{endpoint}"

        time.sleep(self.atraso_requisicao)

        resposta = requests.get(url_completa, headers=self.headers, params=parametros)

        if resposta.status_code == 200:
            try:
                return resposta.json()
            except Exception as e:
                print(f"Falhou ao ler o JSON: {e}")
        else:
            print(f"\nErro. Texto bruto retornado pelo servidor:\n{resposta.text}")

    def busca_estados(self, limite_pagina=100):
        estados = []
        pagina_atual = 1

        while True:
            parametros = {
                'c': 'uf',
                'p': pagina_atual,
                'limite': limite_pagina
            }
            dados = self.requisicao("/core/api/estados", parametros=parametros)

            if dados == None:
                break

            registros = dados.get('registros', [])
            if registros == []:
                break
            estados.extend(registros)
            pagina_atual += 1
        return estados

    def busca_romaneios(self, limite_pagina=100):
        romaneios = []
        pagina_atual = 1

        while True:
            parametros = {
                'pagina': pagina_atual,
                'limite': limite_pagina
            }
            dados = self.requisicao("/arm/api/romaneios", parametros=parametros)

            if dados == None:
                break

            registros = dados.get('registros', [])
            if registros == []:
                break
            romaneios.extend(registros)
            pagina_atual += 1
        return romaneios



