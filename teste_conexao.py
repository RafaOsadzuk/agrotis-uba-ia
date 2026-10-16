from src.extractor import ExtratorAgrotis
from src.database import BancoDeDados

teste = ExtratorAgrotis()
banco = BancoDeDados("data/teste.db")
estados = teste.busca_estados()

# Usando a função nativa len()
print(f"Total de estados extraídos: {len(estados)}")

banco.salvar_estados(estados)
print("Dados salvos no banco com sucesso!")

romaneios = teste.busca_romaneios()
print(f"Total de romaneios: {len(romaneios)}")