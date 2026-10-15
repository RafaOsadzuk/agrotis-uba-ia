from src.extractor import ExtratorAgrotis

# Instancia a classe que lê as variáveis do .env
extrator = ExtratorAgrotis()

# Executa o método paginado
lista_estados = extrator.busca_estados()

print(f"\nSucesso! Total de estados extraídos: {len(lista_estados)}")
print("Amostra dos dois primeiros registros:")
print(lista_estados[:2])