import requests

url = "https://hom-norfilagro.agrotis.io/int/core/api/estados"

headers = {
    'X-AUTH-TOKEN': '01237957708f30fe7af46021e1bd3b3b5a25a5dd8fc5fddd27b0c10417664f570cf472b57b269e4d8798b4d317eae92e603c1a4852a66a0e5638de9caf2ada91'
}

# Parâmetros obrigatórios exigidos pela documentação
parametros = {
    'c': 'uf',
    'p': 1,
    'limite': 100
}

# Inserindo os 'params' na chamada da requisição
resposta = requests.get(url, headers=headers, params=parametros)

if resposta.status_code == 200:
    try:
        dados = resposta.json()
        print("\nSucesso! Estrutura do JSON:")
        print(dados)
    except Exception as e:
        print(f"Falhou ao ler o JSON: {e}")
else:
    print(f"\nErro. Texto bruto retornado pelo servidor:\n{resposta.text}")