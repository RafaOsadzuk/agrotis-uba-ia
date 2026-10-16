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

    def _buscar_paginado(self, endpoint, param_pagina='pagina', param_limite='limite', limite_pagina=100,
                         params_extra=None):
        dados_totais = []
        pagina_atual = 1

        while True:
            parametros = {
                param_pagina: pagina_atual,
                param_limite: limite_pagina
            }
            if params_extra:
                parametros.update(params_extra)

            resposta = self.requisicao(endpoint, parametros=parametros)
            if resposta is None:
                break

            registros = resposta.get('registros') or resposta.get('content') or []
            if not registros:
                break

            dados_totais.extend(registros)
            pagina_atual += 1

        return dados_totais

    def busca_estados(self):
        return self._buscar_paginado("/core/api/estados", param_pagina='p', params_extra={'c': 'uf'})

    def busca_safras(self):
        return self._buscar_paginado("/core/api/safras", param_pagina='p')

    def busca_romaneios(self):
        return self._buscar_paginado("/arm/api/romaneios", param_pagina='pagina', param_limite='limite')

    def busca_beneficiamentos(self, id_empresa, id_safra):
        return self._buscar_paginado("/uba/api/beneficiamentos", param_pagina='page', param_limite='size', params_extra={'idEmpresa': id_empresa, 'idSafra': id_safra})



