import os
from src.database import BancoDeDados
from src.extractor import ExtratorAgrotis


def rodar_teste_etl():
    print("🚀 Iniciando o pipeline de teste ETL Agrotis...\n")

    banco = BancoDeDados(caminho_banco="data/teste.db")
    extrator = ExtratorAgrotis()

    # 1. Extração dos Estados
    print("1/5. Extraindo Estados...")
    estados = extrator.busca_estados()
    print(f"   ✓ {len(estados)} estados encontrados.")

    # 2. Extração de Empresas (Usando o novo método sem paginação)
    print("\n2/5. Extraindo Empresas...")
    empresas = extrator.busca_empresas()
    print(f"   ✓ {len(empresas)} empresas encontradas.")

    # 3. Extração das Safras
    print("\n3/5. Extraindo Safras...")
    safras = extrator.busca_safras()
    print(f"   ✓ {len(safras)} safras encontradas.")

    # 4. Extração dos Romaneios
    print("\n4/5. Extraindo Romaneios...")
    romaneios = extrator.busca_romaneios()
    print(f"   ✓ {len(romaneios)} romaneios encontrados.")

    # 5. Extração Automatizada de Beneficiamentos (Percorrendo as safras)
    id_empresa_padrao = 22369  # ID da empresa configurada
    beneficiamentos_totais = []

    print("\n5/5. Extraindo Beneficiamentos por Safra...")
    for safra in safras:
        identificador = safra.get('identificador') or safra.get('descricao')
        id_safra = safra.get('id')

        if identificador == '25/26':
            print(
                f"   -> Puxando beneficiamentos da Safra: {identificador} (ID: {id_safra})..."
            )
            itens = extrator.busca_beneficiamentos(
                id_empresa=id_empresa_padrao, id_safra=id_safra
            )
            beneficiamentos_totais.extend(itens)

    print(
        f"   ✓ Total de {len(beneficiamentos_totais)} beneficiamentos encontrados."
    )

    # 6. Gravação no SQLite
    print("\n💾 Salvando todas as entidades no SQLite (`data/teste.db`)...")
    banco.salvar_dados(
        lista_estados=estados,
        lista_empresas=empresas,
        lista_safras=safras,
        lista_romaneios=romaneios,
        lista_beneficiamentos=beneficiamentos_totais,
    )

    print("\n✅ Pipeline de ingestão concluído com sucesso!")


if __name__ == "__main__":
    rodar_teste_etl()