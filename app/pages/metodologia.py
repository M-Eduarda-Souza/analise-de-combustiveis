import dash
from dash import html, dcc, Input, Output, State, callback, ctx
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from core.database import (
    listar_opcoes_filtros,
    listar_municipios_por_ufs,
    consultar_detalhe_metodologia,
    carregar_artefatos_modelo,
    obter_intervalo_datas_anp,
)
from core.narrativa import formatar_brl

dash.register_page(__name__, path="/metodologia", name="Metodologia")

OPCOES = listar_opcoes_filtros()
ARTEFATOS = carregar_artefatos_modelo()

PALETA_OKABE_ITO = [
    "#0072B2",
    "#D55E00",
    "#009E73",
    "#CC79A7",
    "#E69F00",
    "#56B4E9",
]


def criar_grafico_vazio(mensagem: str, altura: int = 360) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=mensagem,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font={"size": 14, "color": "#64748B"},
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(
        margin={"l": 40, "r": 20, "t": 24, "b": 24},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=altura,
    )
    return fig


def criar_grafico_validacao_caso(df_caso: pd.DataFrame) -> go.Figure:
    if df_caso.empty:
        return criar_grafico_vazio("Sem série histórica disponível para os filtros selecionados", altura=360)

    fig = go.Figure()
    df_plot = df_caso.copy()
    df_plot["serie"] = (
        df_plot["municipio_fmt"].astype(str)
        + " ("
        + df_plot["uf_fmt"].astype(str)
        + ") — "
        + df_plot["produto_curto"].astype(str)
    )
    series_unicas = df_plot["serie"].unique().tolist()

    if len(series_unicas) == 1:
        nome_serie = series_unicas[0]
        fig.add_trace(
            go.Scatter(
                x=df_plot["data_str"],
                y=df_plot["preco_medio_revenda"],
                mode="lines+markers",
                name="Preço Observado (ANP)",
                line={"color": "#009E73", "width": 2.6},
                marker={"size": 5, "color": "#009E73"},
                hovertemplate=f"<b>Observado ANP — {nome_serie}</b><br>Data: %{{x}}<br>Preço: R$ %{{y:.4f}}/L<extra></extra>",
            )
        )
        df_pred = df_plot.dropna(subset=["y_pred_final"])
        if not df_pred.empty:
            fig.add_trace(
                go.Scatter(
                    x=df_pred["data_str"],
                    y=df_pred["y_pred_final"],
                    mode="lines+markers",
                    name="Previsão Modelo (ML)",
                    line={"color": "#0072B2", "width": 2.6, "dash": "dot"},
                    marker={"size": 5, "color": "#0072B2"},
                    hovertemplate=f"<b>Previsão ML — {nome_serie}</b><br>Data: %{{x}}<br>Preço: R$ %{{y:.4f}}/L<extra></extra>",
                )
            )
    elif len(series_unicas) <= 6:
        for idx, nome_serie in enumerate(series_unicas):
            cor = PALETA_OKABE_ITO[idx % len(PALETA_OKABE_ITO)]
            sub = df_plot[df_plot["serie"] == nome_serie].sort_values("data_str")
            fig.add_trace(
                go.Scatter(
                    x=sub["data_str"],
                    y=sub["preco_medio_revenda"],
                    mode="lines+markers",
                    name=f"Obs. • {nome_serie}",
                    line={"color": cor, "width": 2.4},
                    marker={"size": 4, "color": cor},
                    hovertemplate=f"<b>Obs. {nome_serie}</b><br>Data: %{{x}}<br>Preço: R$ %{{y:.4f}}/L<extra></extra>",
                )
            )
            sub_pred = sub.dropna(subset=["y_pred_final"])
            if not sub_pred.empty:
                fig.add_trace(
                    go.Scatter(
                        x=sub_pred["data_str"],
                        y=sub_pred["y_pred_final"],
                        mode="lines+markers",
                        name=f"ML • {nome_serie}",
                        line={"color": cor, "width": 2.4, "dash": "dot"},
                        marker={"size": 4, "color": cor},
                        hovertemplate=f"<b>ML {nome_serie}</b><br>Data: %{{x}}<br>Preço: R$ %{{y:.4f}}/L<extra></extra>",
                    )
                )
    else:
        df_agg = (
            df_plot.groupby("data_str", as_index=False)
            .agg(
                preco_medio_revenda=("preco_medio_revenda", "mean"),
                y_pred_final=("y_pred_final", "mean"),
            )
            .sort_values("data_str")
        )
        fig.add_trace(
            go.Scatter(
                x=df_agg["data_str"],
                y=df_agg["preco_medio_revenda"],
                mode="lines+markers",
                name="Média Observada (ANP)",
                line={"color": "#009E73", "width": 2.6},
                marker={"size": 5, "color": "#009E73"},
                hovertemplate="<b>Média Observada ANP</b><br>Data: %{x}<br>Preço: R$ %{y:.4f}/L<extra></extra>",
            )
        )
        df_pred = df_agg.dropna(subset=["y_pred_final"])
        if not df_pred.empty:
            fig.add_trace(
                go.Scatter(
                    x=df_pred["data_str"],
                    y=df_pred["y_pred_final"],
                    mode="lines+markers",
                    name="Média Previsão (ML)",
                    line={"color": "#0072B2", "width": 2.6, "dash": "dot"},
                    marker={"size": 5, "color": "#0072B2"},
                    hovertemplate="<b>Média Previsão ML</b><br>Data: %{x}<br>Preço: R$ %{y:.4f}/L<extra></extra>",
                )
            )

    fig.update_xaxes(
        showgrid=False,
        tickangle=-25,
        nticks=14,
        tickfont={"size": 11.5, "color": "#334155"},
    )
    fig.update_yaxes(
        title_text="Preço (R$/L)",
        title_font={"size": 12.5, "color": "#334155"},
        gridcolor="#EDF2F7",
        tickfont={"size": 12, "color": "#334155"},
    )

    fig.update_layout(
        margin={"l": 56, "r": 20, "t": 34, "b": 48},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=360,
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "left", "x": 0},
        hovermode="x unified",
    )
    return fig


def criar_grafico_importancia(df_imp: pd.DataFrame, barras_ativas: list[str] | None = None) -> go.Figure:
    barras_ativas = barras_ativas or []
    if df_imp.empty or df_imp.shape[1] < 2:
        return criar_grafico_vazio("Artefato de importância de variáveis indisponível", altura=270)

    df_base = df_imp.copy()
    cols_nivel = [c for c in df_base.columns if "nivel" in c.lower()]
    if cols_nivel:
        col_nivel = cols_nivel[0]
        sub_mun = df_base[df_base[col_nivel].astype(str).str.upper() == "MUNICIPIO"]
        if not sub_mun.empty:
            df_base = sub_mun

    cols_num = [c for c in df_base.columns if pd.api.types.is_numeric_dtype(df_base[c])]
    cols_txt = [c for c in df_base.columns if c not in cols_num and c not in cols_nivel]
    if not cols_txt:
        cols_txt = [c for c in df_base.columns if c not in cols_num]

    preferidas = [
        c for c in cols_txt
        if any(k in c.lower() for k in ("var", "feat", "atrib", "nome", "col"))
    ]
    col_nome = preferidas[0] if preferidas else (cols_txt[0] if cols_txt else df_base.columns[0])
    col_val = cols_num[0] if cols_num else df_base.columns[1]

    df_plot = df_base[[col_nome, col_val]].copy()
    df_plot[col_nome] = df_plot[col_nome].astype(str)
    df_plot[col_val] = pd.to_numeric(df_plot[col_val], errors="coerce").fillna(0.0)
    df_plot = (
        df_plot.groupby(col_nome, as_index=False)[col_val]
        .mean()
        .sort_values(col_val, ascending=False)
        .head(16)
        .reset_index(drop=True)
    )
    df_plot["valor_barra"] = df_plot[col_val].clip(lower=0.0)

    metade = (len(df_plot) + 1) // 2
    df_esq = df_plot.iloc[:metade].copy()
    df_dir = df_plot.iloc[metade:].copy()

    xmax = max(float(df_plot["valor_barra"].max()) * 1.32, 0.001)

    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.25,
    )

    for col_idx, sub_df in ((1, df_esq), (2, df_dir)):
        if sub_df.empty:
            continue

        cores = [
            "#0072B2" if (not barras_ativas or str(var) in barras_ativas) else "rgba(0, 114, 178, 0.26)"
            for var in sub_df[col_nome]
        ]
        textos = [
            f"<b>{(0.0 if round(float(v), 4) == 0 else float(v)):.4f}</b>".replace(".", ",")
            for v in sub_df[col_val]
        ]

        fig.add_trace(
            go.Bar(
                y=sub_df[col_nome],
                x=sub_df["valor_barra"],
                orientation="h",
                marker={"color": cores},
                text=textos,
                textposition="outside",
                constraintext="none",
                cliponaxis=False,
                textfont={"size": 12, "color": "#000000"},
                customdata=[[float(v)] for v in sub_df[col_val]],
                hovertemplate="<b>%{y}</b><br>Importância: %{customdata[0]:.6f}<extra></extra>",
                showlegend=False,
            ),
            row=1,
            col=col_idx,
        )

    fig.update_xaxes(range=[0, xmax], visible=False)
    fig.update_yaxes(
        autorange="reversed",
        tickfont={"size": 12.5, "color": "#1E293B"},
        ticksuffix="  ",
        automargin=True,
    )

    altura = max(250, 32 * metade + 24)
    fig.update_layout(
        margin={"l": 160, "r": 55, "t": 10, "b": 10},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=altura,
        bargap=0.30,
        clickmode="event",
    )
    return fig


def _parse_multi_param(valor, opcoes_validas: list[str]) -> list[str]:
    if not valor:
        return []
    if isinstance(valor, list):
        itens = [str(x).strip() for x in valor]
    else:
        itens = [x.strip() for x in str(valor).split(",")]
    return [x for x in itens if x in opcoes_validas]


def layout(uf=None, mun=None, comb=None, d1=None, d2=None, **kwargs):
    data_min, data_max = obter_intervalo_datas_anp()
    start_init = str(d1)[:10] if d1 else data_min
    end_init = str(d2)[:10] if d2 else data_max

    ufs_disp = OPCOES["ufs"]
    ufs_parsed = _parse_multi_param(uf, ufs_disp)
    ufs_init = ufs_parsed if ufs_parsed else ([ufs_disp[0]] if ufs_disp else [])

    muns_regs = listar_municipios_por_ufs(ufs_init)
    muns_disp = sorted({r["municipio"] for r in muns_regs})
    muns_parsed = _parse_multi_param(mun, muns_disp)
    muns_init = muns_parsed if muns_parsed else ([muns_disp[0]] if muns_disp else [])

    combs_disp = OPCOES["combustiveis"]
    combs_parsed = _parse_multi_param(comb, combs_disp)
    if combs_parsed:
        combs_init = combs_parsed
    elif "Gasolina" in combs_disp:
        combs_init = ["Gasolina"]
    else:
        combs_init = [combs_disp[0]] if combs_disp else []

    opcoes_mun_init = [
        {
            "label": f"{r['municipio']} ({r['uf']})" if len(ufs_init) != 1 else r["municipio"],
            "value": r["municipio"],
        }
        for r in muns_regs
    ]

    return html.Div(
        children=[
            dcc.Store(id="aba4-barras-imp-selecionadas", data=[]),
            html.Div(
                id="aba4-banner-dinamico",
                className="insight-banner",
                children=[
                    html.Div("ML", className="insight-tag-box"),
                    html.Div(
                        children=[
                            html.Div("Validação Metodológica do Modelo Preditivo", className="insight-headline"),
                            html.Div("", className="insight-body"),
                        ]
                    ),
                ],
            ),
            html.Div(
                style={
                    "display": "grid",
                    "gridTemplateColumns": "1.2fr 1fr 1.25fr 1fr",
                    "gap": "14px",
                    "marginBottom": "14px",
                    "alignItems": "start",
                },
                children=[
                    html.Div(
                        className="card",
                        children=[
                            html.Label("Período de Análise", className="filter-label"),
                            dcc.DatePickerRange(
                                id="aba4-filtro-datas",
                                start_date=start_init,
                                end_date=end_init,
                                min_date_allowed=data_min,
                                max_date_allowed=data_max,
                                display_format="DD/MM/YYYY",
                                start_date_placeholder_text="Data inicial",
                                end_date_placeholder_text="Data final",
                                minimum_nights=0,
                                clearable=True,
                                style={"width": "100%"},
                                className="prev-date-picker",
                            ),
                        ],
                    ),
                    html.Div(
                        className="card",
                        children=[
                            html.Label("Localização (UF)", className="filter-label"),
                            dcc.Dropdown(
                                id="aba4-filtro-uf",
                                options=[{"label": x, "value": x} for x in ufs_disp],
                                value=ufs_init,
                                multi=True,
                                placeholder="Todas as UFs",
                                clearable=True,
                            ),
                        ],
                    ),
                    html.Div(
                        className="card",
                        children=[
                            html.Label("Município Inspecionado", className="filter-label"),
                            dcc.Dropdown(
                                id="aba4-filtro-mun",
                                options=opcoes_mun_init,
                                value=muns_init,
                                multi=True,
                                placeholder="Todos os municípios",
                                clearable=True,
                            ),
                        ],
                    ),
                    html.Div(
                        className="card",
                        children=[
                            html.Label("Combustível", className="filter-label"),
                            dcc.Dropdown(
                                id="aba4-filtro-comb",
                                options=[{"label": x, "value": x} for x in combs_disp],
                                value=combs_init,
                                multi=True,
                                placeholder="Selecione um ou mais combustíveis",
                                clearable=True,
                            ),
                        ],
                    ),
                ],
            ),
            html.Div(
                style={
                    "display": "grid",
                    "gridTemplateColumns": "repeat(3, 1fr)",
                    "gap": "14px",
                    "marginBottom": "14px",
                },
                children=[
                    html.Div(
                        className="kpi-card kpi-card-green",
                        children=[
                            html.Div(
                                children=[
                                    html.Div("Erro Médio Absoluto (MAE)", className="kpi-title"),
                                    html.Div(id="aba4-kpi-mae", className="kpi-value", children="R$ —"),
                                ]
                            ),
                        ],
                    ),
                    html.Div(
                        className="kpi-card kpi-card-skyblue",
                        children=[
                            html.Div(
                                children=[
                                    html.Div("Erro Percentual Médio (MAPE)", className="kpi-title"),
                                    html.Div(id="aba4-kpi-mape", className="kpi-value", children="—"),
                                ]
                            ),
                        ],
                    ),
                    html.Div(
                        className="kpi-card kpi-card-amber",
                        children=[
                            html.Div(
                                children=[
                                    html.Div("Semanas Avaliadas no Caso", className="kpi-title"),
                                    html.Div(id="aba4-kpi-amostras", className="kpi-value", children="0"),
                                    html.Div(id="aba4-kpi-amostras-sub", className="kpi-sub", children=""),
                                ]
                            ),
                        ],
                    ),
                ],
            ),
            html.Div(
                style={"display": "flex", "flexDirection": "column", "gap": "14px", "marginBottom": "14px"},
                children=[
                    html.Div(
                        className="card",
                        children=[
                            html.Div(
                                id="aba4-titulo-validacao",
                                children="Aderência entre Preço Observado e Previsão ML",
                                className="card-title",
                                style={"marginBottom": "10px"},
                            ),
                            dcc.Loading(
                                type="default",
                                color="#0072B2",
                                children=dcc.Graph(
                                    id="aba4-grafico-validacao",
                                    config={"displayModeBar": False, "responsive": True},
                                    style={"width": "100%"},
                                ),
                            ),
                        ],
                    ),
                    html.Div(
                        className="card",
                        children=[
                            html.Div(
                                className="card-title",
                                style={"marginBottom": "10px"},
                                children=[
                                    html.Span("Importância das Variáveis do Modelo"),
                                    html.Button(
                                        "Limpar seleção",
                                        id="aba4-btn-limpar-imp",
                                        n_clicks=0,
                                        className="pill-btn",
                                        style={"display": "none"},
                                    ),
                                ],
                            ),
                            dcc.Graph(
                                id="aba4-grafico-importancia",
                                config={"displayModeBar": False, "responsive": True},
                                style={"width": "100%"},
                            ),
                        ],
                    ),
                ],
            ),
            html.Div(
                className="card",
                children=[
                    html.Div(
                        "Seleção de Modelos por Nível Geográfico",
                        className="card-title",
                        style={"marginBottom": "10px"},
                    ),
                    html.Div(id="aba4-tabela-selecao", className="styled-table-wrapper"),
                ],
            ),
        ]
    )


@callback(
    Output("aba4-filtro-mun", "options"),
    Output("aba4-filtro-mun", "value"),
    Input("aba4-filtro-uf", "value"),
    State("aba4-filtro-mun", "value"),
)
def atualizar_opcoes_mun_aba4(ufs_selecionadas, muns_atuais):
    ufs_lista = ufs_selecionadas or []
    regs = listar_municipios_por_ufs(ufs_lista)
    if not regs:
        return [], []

    mostrar_uf = len(ufs_lista) != 1
    opcoes = [
        {
            "label": f"{r['municipio']} ({r['uf']})" if mostrar_uf else r["municipio"],
            "value": r["municipio"],
        }
        for r in regs
    ]
    disponiveis = {r["municipio"] for r in regs}
    atuais_lista = muns_atuais if isinstance(muns_atuais, list) else ([muns_atuais] if muns_atuais else [])
    val = [m for m in atuais_lista if m in disponiveis]
    return opcoes, val


@callback(
    Output("aba4-barras-imp-selecionadas", "data"),
    Output("aba4-grafico-importancia", "clickData"),
    Input("aba4-grafico-importancia", "clickData"),
    Input("aba4-btn-limpar-imp", "n_clicks"),
    State("aba4-barras-imp-selecionadas", "data"),
    prevent_initial_call=True,
)
def alternar_barras_imp_aba4(click_data, n_limpar, barras_atuais):
    barras_atuais = list(barras_atuais or [])
    if ctx.triggered_id == "aba4-btn-limpar-imp":
        return [], None
    if click_data and click_data.get("points"):
        clicado = str(click_data["points"][0].get("y"))
        if clicado in barras_atuais:
            barras_atuais.remove(clicado)
        elif clicado:
            barras_atuais.append(clicado)
        return barras_atuais, None
    return barras_atuais, None


def _resumir_selecao(itens: list[str] | None, padrao: str) -> str:
    if not itens:
        return padrao
    if len(itens) == 1:
        return itens[0]
    if len(itens) <= 3:
        return ", ".join(itens)
    return f"{itens[0]}, {itens[1]} (+{len(itens) - 2})"


@callback(
    Output("aba4-banner-dinamico", "children"),
    Output("aba4-kpi-mae", "children"),
    Output("aba4-kpi-mape", "children"),
    Output("aba4-kpi-amostras", "children"),
    Output("aba4-kpi-amostras-sub", "children"),
    Output("aba4-titulo-validacao", "children"),
    Output("aba4-grafico-validacao", "figure"),
    Output("aba4-btn-limpar-imp", "style"),
    Output("aba4-grafico-importancia", "figure"),
    Output("aba4-tabela-selecao", "children"),
    Input("aba4-filtro-datas", "start_date"),
    Input("aba4-filtro-datas", "end_date"),
    Input("aba4-filtro-uf", "value"),
    Input("aba4-filtro-mun", "value"),
    Input("aba4-filtro-comb", "value"),
    Input("aba4-barras-imp-selecionadas", "data"),
)
def atualizar_aba4(data_ini, data_fim, ufs, muns, combs, barras_imp):
    ufs = ufs or []
    muns = muns or []
    combs = list(combs or [])
    barras_imp = barras_imp or []

    if not combs:
        banner_vazio = [
            html.Div("ML", className="insight-tag-box"),
            html.Div(
                children=[
                    html.Div("Nenhum combustível selecionado", className="insight-headline"),
                    html.Div(
                        [
                            html.Span("Metodologia", className="insight-badge"),
                            "Selecione ao menos um tipo de combustível no filtro acima para exibir os indicadores, gráficos e tabelas.",
                        ],
                        className="insight-body",
                    ),
                ]
            ),
        ]
        fig_vazia_val = criar_grafico_vazio("Nenhum combustível selecionado", altura=360)
        fig_vazia_imp = criar_grafico_vazio("Nenhum combustível selecionado", altura=270)
        tabela_vazia = html.Div(
            "Nenhum combustível selecionado. Selecione ao menos um combustível no filtro acima para visualizar a tabela.",
            style={"padding": "12px", "color": "#64748B"},
        )
        return (
            banner_vazio,
            "—",
            "—",
            "0",
            "",
            "Aderência Observado vs. Previsão ML",
            fig_vazia_val,
            {"display": "none"},
            fig_vazia_imp,
            tabela_vazia,
        )

    df_caso = consultar_detalhe_metodologia(
        ufs=ufs,
        municipios=muns,
        produtos_curtos=combs,
        data_ini=data_ini,
        data_fim=data_fim,
    )

    df_valid = df_caso.dropna(subset=["preco_medio_revenda", "y_pred_final"]).copy()
    n_semanas = int(df_caso["data_str"].nunique()) if not df_caso.empty else 0
    n_obs = len(df_caso)

    if not df_valid.empty:
        erros_abs = (df_valid["preco_medio_revenda"] - df_valid["y_pred_final"]).abs()
        mae_val = float(erros_abs.mean())
        mape_val = float(((erros_abs / df_valid["preco_medio_revenda"].replace(0, pd.NA)).dropna() * 100.0).mean())
        mae_txt = formatar_brl(mae_val, 4)
        mape_txt = f"{mape_val:.2f}%".replace(".", ",")
    else:
        mae_txt = "—"
        mape_txt = "—"

    amostras_sub = (
        f"{n_obs:,} observações no recorte".replace(",", ".")
        if n_obs > n_semanas
        else ""
    )

    uf_txt = _resumir_selecao(ufs, "Todas as UFs")
    mun_txt = _resumir_selecao(muns, "Todos os municípios")
    comb_txt = _resumir_selecao(combs, "Nenhum combustível")

    foco_var = f" | Variáveis em destaque: {', '.join(barras_imp)}" if barras_imp else ""
    titulo_banner = f"Auditoria Preditiva: {mun_txt} ({uf_txt}) — {comb_txt}"
    corpo_banner = (
        f"Série analisada com {n_semanas} semanas distintas da ANP ({n_obs} registros), erro médio absoluto de {mae_txt}/L "
        f"e desvio percentual médio de {mape_txt}.{foco_var}"
    )
    banner_children = [
        html.Div("ML", className="insight-tag-box"),
        html.Div(
            children=[
                html.Div(titulo_banner, className="insight-headline"),
                html.Div(
                    [html.Span("Metodologia", className="insight-badge"), corpo_banner],
                    className="insight-body",
                ),
            ]
        ),
    ]

    titulo_val = f"Aderência Observado vs. Previsão ML — {mun_txt} ({comb_txt})"
    fig_val = criar_grafico_validacao_caso(df_caso)

    estilo_btn_imp = {"display": "inline-block"} if barras_imp else {"display": "none"}
    fig_imp = criar_grafico_importancia(ARTEFATOS["importancia"], barras_imp)

    df_sel = ARTEFATOS["selecao"]
    if df_sel.empty:
        tabela_sel = html.Div("Artefato de seleção de modelos não encontrado.", style={"padding": "12px", "color": "#64748B"})
    else:
        colunas = list(df_sel.columns)
        linhas = []
        for _, row in df_sel.head(30).iterrows():
            celulas = []
            for c in colunas:
                val = row[c]
                if isinstance(val, float) and not pd.isna(val):
                    celulas.append(html.Td(f"{val:.4f}".replace(".", ","), className="num"))
                else:
                    celulas.append(html.Td("—" if pd.isna(val) else str(val)))
            linhas.append(html.Tr(celulas))

        tabela_sel = html.Table(
            className="styled-table",
            children=[
                html.Thead(html.Tr([html.Th(c) for c in colunas])),
                html.Tbody(linhas),
            ],
        )

    return (
        banner_children,
        mae_txt,
        mape_txt,
        str(n_semanas),
        amostras_sub,
        titulo_val,
        fig_val,
        estilo_btn_imp,
        fig_imp,
        tabela_sel,
    )