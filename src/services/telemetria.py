from src.core.config import GEMINI_MODEL_PRECOS, COTACAO_USD_BRL

def extrair_uso_tokens(resposta):
    usage_metadata = getattr(resposta, 'usage_metadata', None)
    if usage_metadata is None:
        return {
            "tokens_entrada": 0,
            "tokens_cache": 0,
            "tokens_saida": 0,
            "tokens_thinking": 0,
            "tokens_total": 0,
        }
    return {
        "tokens_entrada": getattr(usage_metadata, "prompt_token_count", 0) or 0,
        "tokens_cache": getattr(usage_metadata, "cached_content_token_count", 0) or 0,
        "tokens_saida": getattr(usage_metadata, "candidates_token_count", 0) or 0,
        "tokens_thinking": getattr(usage_metadata, "thoughts_token_count", 0) or 0,
        "tokens_total": getattr(usage_metadata, "total_token_count", 0) or 0,

    }

def calcular_custo(uso_tokens : dict[str, int], modelo : str):
    precos = GEMINI_MODEL_PRECOS.get(modelo)
    if precos is None:
        print("modelo não está cadastrado")
        return 0.0, 0.0

    tokens_entrada = uso_tokens.get("tokens_entrada", 0) or 0
    tokens_cache = uso_tokens.get("tokens_cache", 0) or 0
    tokens_saida = uso_tokens.get("tokens_saida", 0) or 0
    tokens_thinking = uso_tokens.get("tokens_thinking", 0) or 0

    tokens_entrada_normal = max(tokens_entrada - tokens_cache, 0)

    custo_usd = (
        (tokens_entrada_normal * precos["entrada"])
        + (tokens_cache * precos["cache"])
        + ((tokens_saida + tokens_thinking) * precos["saida"])
    ) / 1000000

    custo_brl = custo_usd * COTACAO_USD_BRL

    return custo_usd, custo_brl

def classificar_complexidade(query_sql: str, linhas_retornadas: int = 0) -> str:
    if not query_sql:
        return "simples"

    query_tratada = query_sql.strip().upper()

    if query_tratada in ("", "SEM_SQL"):
        return "simples"

    linhas = linhas_retornadas or 0

    qtd_joins = query_tratada.count("JOIN")
    qtd_selects = query_tratada.count("SELECT")
    tem_clausula_complexa = "UNION" in query_tratada or "WITH " in query_tratada
    tem_clausula_media = (
            "GROUP BY" in query_tratada
            or "HAVING" in query_tratada
            or "CASE WHEN" in query_tratada
    )

    if (qtd_joins >= 2 or qtd_selects > 1 or tem_clausula_complexa or linhas > 50):
        return "complexa"

    elif (
            qtd_joins == 1 or tem_clausula_media or linhas > 10):
        return "media"

    return "simples"


def consolidar_metricas(id_sessao: str, metricas_sql: dict | None, metricas_resposta: dict | None = None,
                        query_sql: str = "", linhas_retornadas_sql: int = 0,
                        tempo_total_s: float | None = None) -> dict:

    chamadas = [m for m in (metricas_sql, metricas_resposta) if m]

    modelos = []

    for c in chamadas:
        modelos_nome = c.get("modelo_usado")

        if modelos_nome and modelos_nome not in modelos:
            modelos.append(modelos_nome)

    modelo_usado = " + ".join(modelos) if modelos else "desconhecido"

    if tempo_total_s is not None:
        tempo_resposta_s = tempo_total_s
    else:
        tempo_resposta_s = sum(item.get("tempo_resposta_s", 0.0) or 0.0 for item in chamadas)

    niveis_thinking = []
    for c in chamadas:
        nivel = c.get("thinking_level")
        if nivel and nivel not in niveis_thinking:
            niveis_thinking.append(nivel)

    thinking_level = " + ".join(niveis_thinking) if niveis_thinking else None
    linhas_retornadas = linhas_retornadas_sql or 0
    complexidade = classificar_complexidade(query_sql, linhas_retornadas)

    return {
        "id_sessao": id_sessao,
        "modelo_usado": modelo_usado,
        "thinking_level": thinking_level,
        "complexidade": complexidade,
        "qtd_chamadas": sum(item.get("qtd_chamadas", 0) or 0 for item in chamadas),
        "tokens_entrada": sum(item.get("tokens_entrada", 0) or 0 for item in chamadas),
        "tokens_cache": sum(item.get("tokens_cache", 0) or 0 for item in chamadas),
        "tokens_saida": sum(item.get("tokens_saida", 0) or 0 for item in chamadas),
        "tokens_thinking": sum(item.get("tokens_thinking", 0) or 0 for item in chamadas),
        "tokens_total": sum(item.get("tokens_total", 0) or 0 for item in chamadas),
        "linhas_retornadas_sql": linhas_retornadas,
        "custo_usd": sum(item.get("custo_usd", 0) or 0 for item in chamadas),
        "custo_brl": sum(item.get("custo_brl", 0) or 0 for item in chamadas),
        "tempo_resposta_s": tempo_resposta_s,
        "tempo_manual_uba_s": None,
    }






