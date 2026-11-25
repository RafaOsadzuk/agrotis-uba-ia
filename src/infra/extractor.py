import time
import requests
from src.core.config import TOKEN, URL_BASE


class ExtratorAgrotis:
    def __init__(self):
        # Configuração da base da URL e credenciais de acesso via Header
        self.URL_BASE = URL_BASE
        self.headers = {
            'X-AUTH-TOKEN': TOKEN,
            'Content-Type': 'application/json'
        }
        # Tempo de pausa padrão entre requisições bem-sucedidas para evitar sobrecarga
        self.atraso_requisicao = 0.25

    def requisicao(self, endpoint, parametros=None, tentativas=3, pausa=3):
        """
         Executa uma requisição HTTP GET genérica com sistema de tentativas (retry).
        Lida automaticamente com instabilidades no servidor (erros 5xx) e falhas de conexão.
        """

        url_completa = f"{self.URL_BASE}{endpoint}"

        for tentativa in range(1, tentativas + 1):
            try:
                resposta = requests.get(
                    url_completa, params=parametros, headers=self.headers, timeout=60
                )
                # Sucesso: Retorna o payload convertido para dicionário/lista Python
                if resposta.status_code == 200:
                    return resposta.json()
                # Falha temporária do servidor: Aguarda e tenta novamente
                elif resposta.status_code in [500, 502, 503, 504]:
                    print(
                         f'⚠️ Instabilidade no servidor ({resposta.status_code}).'
                         f' Tentativa {tentativa}/{tentativas}aguardando'
                         f' {pausa}s...'
                    )
                    time.sleep(pausa)
                    continue # Volta para o início do laço 'for' para a próxima tentativa

                #tratando erros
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

    def _buscar_paginado(self, endpoint, param_pagina='pagina', param_limite='limite',ultimo_id=0, limite_pagina=100,
    params_extra=None):
        """
        Metodo interno (iniciado com '_') para lidar com endpoints que exigem paginação.
        Faz requisições contínuas incrementando a página até que não haja mais registros.
        Adapta-se a diferentes formatos de resposta da API (lista direta, dict com 'registros' ou 'content').
        """
        dados_totais = []
        pagina_atual = 1

        while True:
            parametros = {
                # Monta os parâmetros-base de paginação
                param_pagina: pagina_atual,
                param_limite: limite_pagina
            }
            # Mescla com filtros adicionais, se houverem (ex: idEmpresa)
            if params_extra:
                parametros.update(params_extra)

            print(f"   📄 {endpoint} | Buscando página {pagina_atual}...") # log para verificar os dados enviados
            resposta = self.requisicao(endpoint, parametros=parametros)

            if resposta is None:
                break

            # 2. Normalização: Descobre onde estão os dados de forma segura
            if isinstance(resposta, list):
                lista_registros = resposta
            elif isinstance(resposta, dict):
                lista_registros = resposta.get('content') or resposta.get('registros') or []
            else:
                lista_registros = []

            if not lista_registros:
                break

            id_conhecido = False

            for registro in lista_registros:
                if ultimo_id > 0 and registro.get('id', 0) <= ultimo_id:
                    id_conhecido = True
                    break
                dados_totais.append(registro)

            if id_conhecido:
                break

            if len(lista_registros) < limite_pagina:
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

    def busca_romaneios(self, ultimo_id=0):
        return self._buscar_paginado("/arm/api/romaneios", param_pagina='pagina', param_limite='limite', limite_pagina=50, ultimo_id=ultimo_id)

    def busca_beneficiamentos(self, id_empresa, id_safra, ultimo_id=0):
        return self._buscar_paginado("/uba/api/beneficiamento", param_pagina='page', param_limite='size', limite_pagina=50, ultimo_id=ultimo_id, params_extra={'idEmpresa': id_empresa, 'idSafra': id_safra})



