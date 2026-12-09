from src.infra.database import DatabaseManager
from src.infra.extractor import ExtratorAgrotis
from src.core.config import caminho_banco

class Sincronizador:
    def __init__(self):
        self.database = DatabaseManager(caminho_banco)
        self.extractor = ExtratorAgrotis()
        self.database.criar_tabelas()  # chamada do metodo para verificar se as tabelas existem.

    def sincronizar_tudo(self):
        estados = self.extractor.busca_estados()
        empresas = self.extractor.busca_empresas()
        safras = self.extractor.busca_safras()

        self.database.salvar_dados(
            lista_estados=estados,
            lista_empresas=empresas,
            lista_safras=safras
        )
        # 2. Lê os IDs salvos para buscar os movimentados de cada empresa e safra
        empresas_db, _ = self.database.executar_query("SELECT id FROM EMPRESAS")
        safras_db, _ = self.database.executar_query("SELECT id FROM SAFRAS")

        for (id_empresa,) in empresas_db:
            for (id_safra,) in safras_db:
                self.sincronizar_beneficiamentos(
                    id_empresa=id_empresa,
                    id_safra=id_safra
                )

        # 3. Atualiza os romaneios
        self.sincronizar_romaneios()

    def sincronizar_beneficiamentos(self, id_empresa, id_safra):
        ultimo_id = self.database.obter_ultimo_id('BENEFICIAMENTOS')
        print(f"🔄 Sincronizando beneficiamentos (último ID no banco: {ultimo_id})...")
        novos_dados = self.extractor.busca_beneficiamentos(id_empresa, id_safra, ultimo_id=ultimo_id)

        if not novos_dados:
            print("Os beneficiamentos já estão atualizados!")
            return

        self.database.salvar_dados(lista_beneficiamentos=novos_dados)
        print(f"✅ {len(novos_dados)} novos registros salvos...")

    def sincronizar_romaneios(self):
        ultimo_id = self.database.obter_ultimo_id('ROMANEIOS')
        print(f"🔄 Sincronizando romaneios (último ID no banco: {ultimo_id})...")
        novos_dados = self.extractor.busca_romaneios(ultimo_id)

        if not novos_dados:
            print("Os romaneios já estão atualizados!")
            return

        self.database.salvar_dados(lista_romaneios=novos_dados)
        print(f"✅ {len(novos_dados)} novos registros salvos...")


if __name__ == "__main__":
    sincronizador = Sincronizador()
    sincronizador.sincronizar_tudo()