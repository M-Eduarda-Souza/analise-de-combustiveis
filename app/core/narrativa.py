import pandas as pd

_NOME_PARA_MES = {
    "Janeiro": 1, "Fevereiro": 2, "Março": 3, "Abril": 4,
    "Maio": 5, "Junho": 6, "Julho": 7, "Agosto": 8,
    "Setembro": 9, "Outubro": 10, "Novembro": 11, "Dezembro": 12,
}


def formatar_brl(valor: float, casas: int = 2) -> str:
    if valor is None or pd.isna(valor):
        return "—"
    return f"R$ {valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def resumir_lista_filtro(itens: list[str] | None, padrao: str = "Todos") -> str:
    if not itens:
        return padrao
    if len(itens) == 1:
        return itens[0]
    if len(itens) <= 3:
        return ", ".join(itens)
    return f"{itens[0]}, {itens[1]} (+{len(itens) - 2})"


def _chave_mes_ano(item: str) -> tuple[int, int]:
    try:
        mes_txt, ano_txt = item.split("/")
        return int(ano_txt), _NOME_PARA_MES.get(mes_txt, 0)
    except Exception:
        return 0, 0


def formatar_periodo_mes_ano(meses_anos: list[str] | None) -> str:
    if not meses_anos:
        return ""
    ordenados = sorted(set(meses_anos), key=_chave_mes_ano)
    if len(ordenados) == 1:
        return ordenados[0]

    chaves = [_chave_mes_ano(m) for m in ordenados]
    sem_quebra = all(
        (chaves[i][0] * 12 + chaves[i][1]) - (chaves[i - 1][0] * 12 + chaves[i - 1][1]) == 1
        for i in range(1, len(chaves))
    )
    if sem_quebra:
        return f"{ordenados[0]} - {ordenados[-1]}"
    return ", ".join(ordenados)


def gerar_narrativa_aba1(
    kpi: dict,
    comb_df: pd.DataFrame,
    spark_df: pd.DataFrame,
    loc_df: pd.DataFrame,
    meses_anos: list[str],
    ufs: list[str],
    municipio: str,
    dia_ini: int,
    dia_fim: int,
    combustiveis_ativos: list[str] | None = None,
) -> tuple[str, str]:
    n_reg = int(kpi.get("n_registros") or 0)
    combustiveis_ativos = combustiveis_ativos or []

    local_txt = (
        f"no município de {municipio}"
        if municipio and municipio != "Todos"
        else (f"em {resumir_lista_filtro(ufs)}" if ufs else "em todos os municípios monitorados")
    )
    periodo_fmt = formatar_periodo_mes_ano(meses_anos)
    periodo_txt = f"período {periodo_fmt}" if periodo_fmt else "série histórica 2024–2026"
    comb_txt = f" ({', '.join(combustiveis_ativos)})" if combustiveis_ativos else ""

    if n_reg == 0 or comb_df.empty:
        return (
            "Nenhum registro atende à combinação atual de filtros",
            f"Recorte: {periodo_txt}, {local_txt}, dias {dia_ini} a {dia_fim}{comb_txt}. "
            "Achado: 0 amostras encontradas na base da ANP para esse cruzamento. "
            "Ação sugerida: amplie o intervalo de dias ou remova restrições de Mês/Ano e Localização.",
        )

    comb_ord = comb_df.sort_values("media_venda", ascending=False).reset_index(drop=True)
    preco_medio_recorte = float(kpi.get("media_venda") or 0.0)

    if len(combustiveis_ativos) == 1:
        foco = combustiveis_ativos[0]
        titulo = f"Filtro ativo em {foco}: preço médio de {formatar_brl(preco_medio_recorte, 4)}/L"
    elif len(combustiveis_ativos) > 1:
        titulo = f"Seleção de {len(combustiveis_ativos)} combustíveis ({', '.join(combustiveis_ativos)}): média de {formatar_brl(preco_medio_recorte, 4)}/L"
    else:
        lider = comb_ord.iloc[0]
        lider_nome = lider["produto"]
        lider_preco = float(lider["media_venda"])
        if len(comb_ord) >= 2 and abs(lider_preco - float(comb_ord.iloc[1]["media_venda"])) < 0.005:
            segundo_nome = comb_ord.iloc[1]["produto"]
            titulo = f"Empate técnico: {lider_nome} e {segundo_nome} lideram o preço médio ({formatar_brl(lider_preco, 4)}/L)"
        else:
            titulo = f"{lider_nome} apresenta o maior preço médio ({formatar_brl(lider_preco, 4)}/L)"

    aviso_amostra = f" (amostra reduzida de {n_reg} registros)" if n_reg < 5 else ""
    texto_descrever = (
        f"Recorte ativo: {n_reg:,} registros semanais {local_txt}, {periodo_txt} (dias {dia_ini} a {dia_fim}){comb_txt}{aviso_amostra}."
        .replace(",", ".")
    )

    var_periodo_pct = 0.0
    if not spark_df.empty and len(spark_df) >= 2:
        p_ini = float(spark_df["media_venda"].iloc[0] or 0.0)
        p_fim = float(spark_df["media_venda"].iloc[-1] or 0.0)
        if p_ini > 0:
            var_periodo_pct = ((p_fim - p_ini) / p_ini) * 100.0

    media_ml = kpi.get("media_prevista_ml")
    var_ml = kpi.get("var_prevista_pct")
    tem_ml = media_ml is not None and not pd.isna(media_ml) and var_ml is not None and not pd.isna(var_ml)

    melhor_mun_txt = ""
    if not loc_df.empty and (not municipio or municipio == "Todos"):
        top_mun = loc_df.iloc[0]
        melhor_mun_txt = f" em {top_mun['municipio']} ({formatar_brl(float(top_mun['media_local']), 4)}/L)"

    mapa_precos = dict(zip(comb_ord["produto"], comb_ord["media_venda"]))
    paridade_txt = ""
    if (
        (not combustiveis_ativos or ("Etanol" in combustiveis_ativos and "Gasolina" in combustiveis_ativos))
        and "Etanol" in mapa_precos
        and "Gasolina" in mapa_precos
        and mapa_precos["Gasolina"] > 0
    ):
        razao = (mapa_precos["Etanol"] / mapa_precos["Gasolina"]) * 100.0
        paridade_txt = f" Paridade Etanol/Gasolina em {razao:.1f}%."

    if tem_ml:
        sinal_ml = "+" if var_ml >= 0 else ""
        sinal_per = "+" if var_periodo_pct >= 0 else ""
        texto_destacar = (
            f" Achado: média observada de {formatar_brl(preco_medio_recorte, 4)}/L "
            f"(variação de {sinal_per}{var_periodo_pct:.2f}% no intervalo) e projeção ML de "
            f"{formatar_brl(float(media_ml), 4)}/L ({sinal_ml}{var_ml:.2f}%).{paridade_txt}"
        )
        if var_ml >= 0.25 or var_periodo_pct >= 0.60:
            texto_agir = f" Ação recomendada: antecipar o abastecimento nesta semana antes de novos repasses{melhor_mun_txt}."
        elif var_ml <= -0.25 or var_periodo_pct <= -0.60:
            texto_agir = f" Ação recomendada: fracionar compras imediatas para aproveitar a tendência de queda{melhor_mun_txt}."
        elif "Etanol" in mapa_precos and "Gasolina" in mapa_precos and (mapa_precos["Etanol"] / mapa_precos["Gasolina"]) <= 0.70:
            texto_agir = f" Ação recomendada: priorizar Etanol na frota flex (abaixo do limiar de 70%){melhor_mun_txt}."
        else:
            texto_agir = f" Ação recomendada: concentrar o abastecimento nos postos de menor preço{melhor_mun_txt}."
    else:
        mais_barato = comb_ord.iloc[-1]
        spread = float(comb_ord.iloc[0]["media_venda"]) - float(mais_barato["media_venda"])
        sinal_per = "+" if var_periodo_pct >= 0 else ""
        texto_destacar = (
            f" Achado: variação de {sinal_per}{var_periodo_pct:.2f}% no intervalo e diferença de "
            f"{formatar_brl(spread, 4)}/L entre {comb_ord.iloc[0]['produto']} e {mais_barato['produto']} "
            f"({formatar_brl(float(mais_barato['media_venda']), 4)}/L).{paridade_txt}"
        )
        if var_periodo_pct >= 0.60:
            texto_agir = f" Ação recomendada: antecipar reposições devido à curva de alta no período{melhor_mun_txt}."
        elif var_periodo_pct <= -0.60:
            texto_agir = f" Ação recomendada: aproveitar o recuo recente de preços para abastecer{melhor_mun_txt}."
        else:
            texto_agir = f" Ação recomendada: priorizar {mais_barato['produto']} ou abastecer{melhor_mun_txt}."

    return titulo, texto_descrever + texto_destacar + texto_agir


def gerar_narrativa_relatorio(
    comb_df: pd.DataFrame,
    gasto_total: float,
    meses_anos: list[str],
    ufs: list[str],
    dia_ini: int,
    dia_fim: int,
) -> tuple[str, str]:
    local_txt = resumir_lista_filtro(ufs, "todos os estados")
    periodo_fmt = formatar_periodo_mes_ano(meses_anos)
    periodo_txt = periodo_fmt if periodo_fmt else "2024–2026"

    if comb_df.empty:
        return (
            "Nenhum dado disponível para calcular o relatório neste recorte",
            f"Recorte: {local_txt}, {periodo_txt} (dias {dia_ini} a {dia_fim}). "
            "Achado: combinação sem amostras na base da ANP. "
            "Ação sugerida: selecione ao menos um combustível e amplie o período.",
        )

    lider = comb_df.iloc[0]
    titulo = f"Gasto total estimado de {formatar_brl(gasto_total, 2)} com destaque para {lider['produto']}"

    mapa_precos = dict(zip(comb_df["produto"], comb_df["preco_medio"]))
    nota_paridade = ""
    if "Etanol" in mapa_precos and "Gasolina" in mapa_precos and mapa_precos["Gasolina"] > 0:
        razao = (mapa_precos["Etanol"] / mapa_precos["Gasolina"]) * 100.0
        if razao <= 70.0:
            nota_paridade = f" Paridade Etanol/Gasolina em {razao:.1f}% (favorável ao Etanol)."
            acao = "Ação recomendada: concentrar o abastecimento da frota flex em Etanol para reduzir o gasto semanal."
        else:
            nota_paridade = f" Paridade Etanol/Gasolina em {razao:.1f}% (acima do limite de 70%)."
            acao = "Ação recomendada: priorizar Gasolina Comum nos veículos flex e monitorar o ranking municipal à direita."
    else:
        acao = "Ação recomendada: redistribuir o volume entre os postos dos municípios com menor desembolso listado à direita."

    corpo = (
        f"Recorte ativo: {len(comb_df)} combustível(is) selecionado(s) em {local_txt}, período {periodo_txt} (dias {dia_ini} a {dia_fim}). "
        f"Achado: {lider['produto']} responde por {formatar_brl(lider['gasto_simulado'], 2)} ({lider['litros']:.0f} L a {formatar_brl(lider['preco_medio'], 4)}/L).{nota_paridade} "
        + acao
    )
    return titulo, corpo


def gerar_narrativa_simulacao(
    custo_projetado: float,
    custo_atual: float,
    comb_df: pd.DataFrame,
    ufs: list[str],
    dia_ini: int,
    dia_fim: int,
    reajuste_pct: float,
) -> tuple[str, str]:
    local_txt = resumir_lista_filtro(ufs, "todos os estados")
    qtd_dias = max(1, int(dia_fim) - int(dia_ini) + 1)

    if comb_df.empty:
        return (
            "Recorte sem dados suficientes para projeção de cenário",
            f"Recorte: {local_txt}, {qtd_dias} dia(s) (dias {dia_ini} a {dia_fim}), reajuste de {reajuste_pct:+.1f}%. "
            "Achado: 0 observações encontradas. Ação sugerida: selecione ao menos um combustível ou amplie o período.",
        )

    delta_rs = custo_projetado - custo_atual
    if abs(reajuste_pct) < 0.05:
        cenario_nome = "Cenário Base (Previsão ML sem choque adicional)"
    elif reajuste_pct > 0:
        cenario_nome = f"Cenário de Alta ({reajuste_pct:+.1f}% sobre previsão ML)"
    else:
        cenario_nome = f"Cenário de Alívio ({reajuste_pct:+.1f}% sobre previsão ML)"

    lider = comb_df.iloc[0]
    titulo = f"Custo projetado de {formatar_brl(custo_projetado, 2)} ({qtd_dias} dias) no {cenario_nome}"

    sinal_rs = "+" if delta_rs >= 0 else "-"
    corpo = (
        f"Recorte ativo: {cenario_nome} em {local_txt}, período de {qtd_dias} dia(s) (dias {dia_ini} a {dia_fim}). "
        f"Achado: o desembolso passa de {formatar_brl(custo_atual, 2)} para {formatar_brl(custo_projetado, 2)} "
        f"(variação líquida de {sinal_rs}{formatar_brl(abs(delta_rs), 2)}), liderado por {lider['produto']} "
        f"({formatar_brl(lider['custo_projetado'], 2)}). "
    )
    if delta_rs > 25.0:
        corpo += "Ação recomendada: antecipar compras antes do repasse e revisar a reserva orçamentária."
    elif delta_rs < -25.0:
        corpo += "Ação recomendada: postergar reposições não urgentes para capturar a economia projetada."
    else:
        corpo += "Ação recomendada: manter o planejamento previsto para o período dentro da margem operacional."

    return titulo, corpo