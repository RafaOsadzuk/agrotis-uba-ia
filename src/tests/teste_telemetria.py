from types import SimpleNamespace

GEMINI_MODEL_PRECOS = {
    "gemini-3.1-flash-lite": {"entrada": 0.25, "saida": 1.50, "cache": 0.025},
    "gemini-3.5-flash-lite": {"entrada": 0.30, "saida": 2.50, "cache": 0.03},
    "gemini-3.6-flash": {"entrada": 1.50, "saida": 7.50, "cache": 0.15},
    "gemini-3.8-flash": {"entrada": 0.75, "saida": 3.75, "cache": 0.075},
    "gemini-4-hydrogen": {"entrada": 1.50, "saida": 7.50, "cache": 0.15},
}
COTACAO_USD_BRL = 5.6752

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

def calcular_custo(uso_tokens: dict[str, int], modelo: str):
    precos = GEMINI_MODEL_PRECOS.get(modelo)
    if precos is None:
        print(f"modelo não está cadastrado: {modelo}")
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
    ) / 1_000_000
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
    if qtd_joins >= 2 or qtd_selects > 1 or tem_clausula_complexa or linhas > 50:
        return "complexa"
    elif qtd_joins == 1 or tem_clausula_media or linhas > 10:
        return "media"
    return "simples"

def consolidar_metricas(
    id_sessao: str,
    metricas_sql: dict | None,
    metricas_resposta: dict | None = None,
    query_sql: str = "",
    linhas_retornadas_sql: int = 0,
    tempo_total_s: float | None = None,
) -> dict:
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

# Test 1
resp1 = SimpleNamespace(usage_metadata=SimpleNamespace(
    prompt_token_count=1000,
    cached_content_token_count=200,
    candidates_token_count=100,
    thoughts_token_count=50,
    total_token_count=1150,
))
uso1 = extrair_uso_tokens(resp1)
usd1, brl1 = calcular_custo(uso1, "gemini-3.5-flash-lite")
print("T1 uso:", uso1)
print(f"T1 usd: {usd1:.8f} | brl: {brl1:.10f}")

# Test 2: Missing & None
uso_sem_meta = extrair_uso_tokens(SimpleNamespace())
resp_nulos = SimpleNamespace(usage_metadata=SimpleNamespace(
    prompt_token_count=500,
    cached_content_token_count=None,
    candidates_token_count=80,
    thoughts_token_count=None,
    total_token_count=580,
))
uso_nulos = extrair_uso_tokens(resp_nulos)
print("T2 sem meta:", uso_sem_meta)
print("T2 com nulos:", uso_nulos)

# Test 3: Unknown model
usd3, brl3 = calcular_custo(uso1, "modelo-inexistente")
print("T3 desconhecido:", usd3, brl3)

# Test 4: Classification
casos = [
    (None, 0, "simples"),
    ("", 0, "simples"),
    ("SEM_SQL", 0, "simples"),
    ("  sem_sql  ", 0, "simples"),
    ("SELECT COUNT(*) FROM SAFRAS WHERE ativo = 1", 1, "simples"),
    ("SELECT nome_produtor, SUM(quantidadeRolinhos) FROM BENEFICIAMENTOS GROUP BY nome_produtor", 15, "media"),
    ("SELECT b.nome_produtor, s.descricao FROM BENEFICIAMENTOS b JOIN SAFRAS s ON b.id_safra = s.id", 5, "media"),
    ("SELECT nome_fazenda FROM EMPRESAS", 11, "media"),
    ("SELECT nome_fazenda FROM EMPRESAS", 51, "complexa"),
    ("SELECT * FROM ROMANEIOS r JOIN SAFRAS s ON r.id_safra = s.id JOIN EMPRESAS e ON r.nome_fazenda = e.nome_fazenda", 3, "complexa"),
    ("SELECT nome_produtor FROM BENEFICIAMENTOS WHERE quantidadeRolinhos > (SELECT AVG(quantidadeRolinhos) FROM BENEFICIAMENTOS)", 4, "complexa"),
    ("WITH cte AS (SELECT id FROM SAFRAS) SELECT * FROM cte", 2, "complexa"),
    ("SELECT nome_produtor FROM BENEFICIAMENTOS UNION SELECT nome_pessoa FROM ROMANEIOS", 8, "complexa"),
]
for sql, lin, esperado in casos:
    obtido = classificar_complexidade(sql, lin)
    assert obtido == esperado, f"Falhou: {sql!r} ({lin}) -> {obtido} != {esperado}"
print("T4 OK: todos", len(casos), "casos de complexidade passaram!")

# Test 5: Fallback between 2 models + 60 lines
resp_sql = SimpleNamespace(usage_metadata=SimpleNamespace(
    prompt_token_count=1500, cached_content_token_count=0,
    candidates_token_count=120, thoughts_token_count=0, total_token_count=1620
))
uso_sql = extrair_uso_tokens(resp_sql)
usd_sql, brl_sql = calcular_custo(uso_sql, "gemini-3.6-flash")
m_sql = {
    "modelo_usado": "gemini-3.6-flash",
    "thinking_level": None,
    "qtd_chamadas": 1,
    **uso_sql,
    "custo_usd": usd_sql,
    "custo_brl": brl_sql,
    "tempo_resposta_s": 1.4,
}

resp_nat = SimpleNamespace(usage_metadata=SimpleNamespace(
    prompt_token_count=2000, cached_content_token_count=500,
    candidates_token_count=300, thoughts_token_count=100, total_token_count=2400
))
uso_nat = extrair_uso_tokens(resp_nat)
usd_nat, brl_nat = calcular_custo(uso_nat, "gemini-3.5-flash-lite")
m_nat = {
    "modelo_usado": "gemini-3.5-flash-lite",
    "thinking_level": None,
    "qtd_chamadas": 1,
    **uso_nat,
    "custo_usd": usd_nat,
    "custo_brl": brl_nat,
    "tempo_resposta_s": 1.8,
}

cons5 = consolidar_metricas(
    id_sessao="sessao-simulada-1",
    metricas_sql=m_sql,
    metricas_resposta=m_nat,
    query_sql="SELECT nome_produtor, SUM(quantidadeRolinhos) FROM BENEFICIAMENTOS GROUP BY nome_produtor",
    linhas_retornadas_sql=60,
    tempo_total_s=3.5,
)
print("T5 sql:", f"usd={usd_sql:.8f} brl={brl_sql:.10f}")
print("T5 nat:", f"usd={usd_nat:.8f} brl={brl_nat:.10f}")
print("T5 consolidado:", cons5)

# Test 6: SEM_SQL (1 call) + tempo_total_s=None
cons6 = consolidar_metricas(
    id_sessao="sessao-simulada-2",
    metricas_sql=m_sql,
    metricas_resposta=None,
    query_sql="SEM_SQL",
    linhas_retornadas_sql=0,
    tempo_total_s=None,
)
print("T6 SEM_SQL:", cons6["modelo_usado"], cons6["qtd_chamadas"], cons6["complexidade"], cons6["tempo_resposta_s"])

# Test 7: Same model + tempo_total_s=0.0
m_nat_mesmo = {**m_nat, "modelo_usado": "gemini-3.6-flash"}
cons7 = consolidar_metricas(
    id_sessao="sessao-simulada-3",
    metricas_sql=m_sql,
    metricas_resposta=m_nat_mesmo,
    query_sql="SELECT COUNT(*) FROM SAFRAS",
    linhas_retornadas_sql=1,
    tempo_total_s=0.0,
)
print("T7 mesmo modelo + 0.0s:", cons7["modelo_usado"], cons7["qtd_chamadas"], cons7["complexidade"], cons7["tempo_resposta_s"])

# Check Test 8: None as linhas_retornadas_sql and empty both calls
cons8 = consolidar_metricas("sessao-simulada-4", None, None, "", None, None)
print("T8 tudo vazio:", cons8)