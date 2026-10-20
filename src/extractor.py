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

    def requisicao(self, endpoint, parametros=None, tentativas=3, pausa=3):
        url_completa = f"{self.URL_BASE}{endpoint}"

        for tentativa in range(1, tentativas + 1):
            try:
                resposta = requests.get(
                    url_completa, params=parametros, headers=self.headers, timeout=60
                )

                if resposta.status_code == 200:
                    return resposta.json()

                elif resposta.status_code in [500, 502, 503, 504]:
                    print(
                         f'⚠️ Instabilidade no servidor ({resposta.status_code}).'
                         f' Tentativa {tentativa}/{tentativas}aguardando'
                         f' {pausa}s...'
                    )
                    time.sleep(pausa)

                else:
                    print(
                        f'Erro HTTP {resposta.status_code} no endpoint {endpoint}'
                        f' {resposta.text}'
                    )
                    return None
            except Exception as e:
                print(
                    f'⚠️ Falha de conexão na tentativa {tentativa}/{tentativas}: {e}'
                )
                time.sleep(pausa)

            print(f'❌ Falha definitiva no endpoint {endpoint} após {tentativas} tentativas.')
            return None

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

            if isinstance(resposta, list):
                registros = resposta
            elif isinstance(resposta, dict):
                registros = resposta.get('registros') or resposta.get('content') or []
            else:
                registros = []
            if not registros:
                break

            dados_totais.extend(registros)
            if len(registros) < limite_pagina:
                break

            pagina_atual += 1
            time.sleep(0.5)
        return dados_totais

    def busca_estados(self):
        return self._buscar_paginado("/core/api/estados", param_pagina='p', params_extra={'c': 'uf'})

    def busca_empresas(self):
        resposta = self.requisicao("/core/api/empresas/sem-paginacao")

        # Se a API retornar a lista direta de empresas
        if isinstance(resposta, list):
            return resposta

        # Caso em algum momento a API venha envelopada em dicionário
        return (
                (resposta or {}).get('registros')
                or (resposta or {}).get('content')
                or []
        )

    def busca_safras(self):
        return self._buscar_paginado("/core/api/safras", param_pagina='p')

    def busca_romaneios(self):
        return self._buscar_paginado("/arm/api/romaneios", param_pagina='pagina', param_limite='limite', limite_pagina=50)

    def busca_beneficiamentos(self, id_empresa, id_safra):
        return self._buscar_paginado("/uba/api/beneficiamento", param_pagina='page', param_limite='size', limite_pagina=50, params_extra={'idEmpresa': id_empresa, 'idSafra': id_safra})



