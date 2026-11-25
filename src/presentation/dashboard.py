import pandas as pd
import streamlit as st

class Dashboard:
    # metodo que não utiliza self para rodas
    @staticmethod
    def exibir(resultado_bruto, colunas):
        # Proteção: se a query não retornar dados ou colunas, encerra a função silenciosamente
        if not resultado_bruto or not colunas:
            st.info("📊 A consulta foi concluída, mas não foram encontrados registos correspondentes a estes filtros.")
            return

        if not isinstance(resultado_bruto, list) or not isinstance(colunas, list):
            return

        try:
            # converte o resultado bruto do banco em tabela interativa do pandas (dataframe)
            df = pd.DataFrame(resultado_bruto, columns=colunas)
            if len(df.columns) > 1:
                colunas_rotulo = df.columns[:-1]
                df[colunas_rotulo] = df[colunas_rotulo].fillna("valor não informado")
            else:
                df = df.fillna("valor não informado")
        except Exception:
            st.warning("⚠️ Os dados retornados não puderam ser formatados no dashboard.")
            return

        # CENÁRIO 1: O resultado tem apenas 1 linha (Ideal para KPIs, Totais e Médias)
        if len(df) == 1:
            # cria colunas visuais na mesma quantidade de colunas do dataframe
            tela_colunas = st.columns(len(df.columns))

            for i, coluna in enumerate(df.columns):
                valor = df[coluna].iloc[0]

                tela_colunas[i].metric(label=coluna, value=valor)

        # CENÁRIO 2: O resultado tem mais de 1 linha (Ideal para Gráficos e Comparações)
        elif len(df) > 1:
            coluna_metrica = df.columns[-1]

            # Se houver 3 ou mais colunas (ex: Produtor, Safra, Quantidade)
            if len(df.columns) > 2:
                # 1. Junta os valores de todas as colunas (exceto a última) usando '/'
                eixo_x = df.iloc[:, :-1].apply(lambda linha: ' / '.join(str(valor) for valor in linha), axis=1)

                # 2. Junta os cabeçalhos originais para nomear o eixo
                nome_eixo_x = ' / '.join(df.columns[:-1])


                # 3. Cria um novo DataFrame focado apenas no gráfico
                df_grafico = pd.DataFrame({
                    nome_eixo_x: eixo_x,
                    coluna_metrica: df[coluna_metrica]
                }).set_index(nome_eixo_x)
            # Se houver apenas 2 colunas
            else:
                df_grafico = df[[df.columns[0], df.columns[1]]].set_index(df.columns[0])

            # Renderiza o gráfico de barras na tela usando o DataFrame preparado
            st.bar_chart(df_grafico)

        with st.expander("Ver tabela de dados"):
            st.dataframe(df, use_container_width=True)