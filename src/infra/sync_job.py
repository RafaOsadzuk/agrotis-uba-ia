from src.infra.database import DatabaseManager
from src.infra.extractor import ExtratorAgrotis
from src.core.config import caminho_banco

class Sincronizador:
    def __init__(self):
        self.database = DatabaseManager(caminho_banco)
        self.extractor = ExtratorAgrotis()
        self.database.criar_tabelas()  # chamada do metodo para verificar se as tabelas existem.

    def sincronizar_beneficiamentos(self, id_empresa, id_safra):

        ultimo_id = self.database.obter_ultimo_id('BENEFICIAMENTOS') # obtem ultimo id registrado na tabela
        print(f"🔄 Sincronizando beneficiamentos (último ID no banco: {ultimo_id})...")
        novos_dados = self.extractor.busca_beneficiamentos(id_empresa, id_safra, ultimo_id=ultimo_id) #valida ultimo id salvo e salva em uma variável

        if not novos_dados:
            print("Os beneficiamentos já estão atualizados!")
            return

        self.database.salvar_dados(lista_beneficiamentos=novos_dados)
        print(f"✅ {len(novos_dados)} novos registros salvos...")

    def sincronizar_romaneios(self):

        ultimo_id = self.database.obter_ultimo_id('ROMANEIOS')
        print(f"🔄 Sincronizando beneficiamentos (último ID no banco: {ultimo_id})...")
        novos_dados = self.extractor.busca_romaneios(ultimo_id)
        if not novos_dados:
            print("Os romaneios já estão atualizados!")
            return

        self.database.salvar_dados(lista_romaneios=novos_dados)
        print(f"✅ {len(novos_dados)} novos registros salvos...")


if __name__ == "__main__":
    sincronizador = Sincronizador()

    empresas, _ = sincronizador.database.executar_query("SELECT id FROM EMPRESAS")
    safras, _ = sincronizador.database.executar_query(f"SELECT id FROM SAFRAS")
    for (id_empresa,) in empresas:
        for (id_safra,) in safras:
            sincronizador.sincronizar_beneficiamentos(
                id_empresa=id_empresa,
                id_safra=id_safra
            )
    sincronizador.sincronizar_romaneios()