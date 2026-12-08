import dash
from dash import html, dcc, Input, Output, State, callback, ALL, ctx
import plotly.graph_objects as go

from core.database import listar_opcoes_filtros, consultar_recorte_aba1
from core.narrativa import (
    gerar_narrativa_aba1,
    formatar_brl,
    formatar_periodo_mes_ano,
)

dash.register_page(__name__, path="/", name="Análise Geral")

OPCOES = listar_opcoes_filtros()


def criar_sparkline(df_spark, coluna_y: str, cor_hex: str) -> go.Figure:
    fig = go.Figure()
    if not df_spark.empty and coluna_y in df_spark.columns:
        y_vals = df_spark[coluna_y].dropna()
        x_vals = list(range(len(y_vals)))
        if len(y_vals) > 0:
            r, g, b = int(cor_hex[1:3], 16), int(cor_hex[3:5], 16), int(cor_hex[5:7], 16)
            fig.add_trace(
                go.Scatter(
                    x=x_vals,
                    y=y_vals,
                    mode="lines+markers",
                    line={"color": cor_hex, "width": 3, "shape": "spline"},
                    marker={"size": [0] * (len(y_vals) - 1) + [7], "color": cor_hex},
                    fill="tozeroy",
                    fillcolor=f"rgba({r}, {g}, {b}, 0.14)",
                    hoverinfo="skip",
                )
            )
            ymin, ymax = float(y_vals.min()), float(y_vals.max())
            margem = max((ymax - ymin) * 0.25, 0.02)
            fig.update_yaxes(range=[ymin - margem, ymax + margem])

    fig.update_layout(
        margin={"l": 2, "r": 6, "t": 4, "b": 4},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis={"visible": False},
        yaxis={"visible": False},
        showlegend=False,
        height=54,
        width=105,
    )
    return fig


def criar_grafico_barras_horizontais(comb_df, combustiveis_ativos: list[str] | None = None) -> go.Figure:
    fig = go.Figure()
    combustiveis_ativos = combustiveis_ativos or []
    if comb_df.empty:
        fig.add_annotation(
            text="Sem dados para exibir no recorte selecionado",
            xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
            font={"size": 14, "color": "#64748B"},
        )
    else:
        df_plot = comb_df.sort_values("media_venda", ascending=True)
        textos = [f"<b>{formatar_brl(v, 4)}</b>" for v in df_plot["media_venda"]]
        xmax = float(df_plot["media_venda"].max()) * 1.25

        cores = []
        for prod in df_plot["produto"]:
            if not combustiveis_ativos or prod in combustiveis_ativos:
                cores.append("#0072B2")
            else:
                cores.append("rgba(0, 114, 178, 0.26)")

        fig.add_trace(
            go.Bar(
                y=df_plot["produto"],
                x=df_plot["media_venda"],
                orientation="h",
                marker={"color": cores},
                text=textos,
                textposition="outside",
                textfont={"size": 13, "color": "#000000"},
                hovertemplate="<b>%{y}</b><br>Preço Médio: %{text}/L<extra></extra>",
            )
        )
        fig.update_xaxes(range=[0, xmax], visible=False)
        fig.update_yaxes(
            tickfont={"size": 13.5, "color": "#1E293B"},
            automargin=True,
        )

    fig.update_layout(
        margin={"l": 8, "r": 35, "t": 6, "b": 6},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=315,
        bargap=0.32,
        clickmode="event",
    )
    return fig


def layout(mes_ano=None, uf=None, mun="Todos", d1="1", d2="31", **kwargs):
    try:
        dia_ini = max(1, min(31, int(d1)))
        dia_fim = max(dia_ini, min(31, int(d2)))
    except (ValueError, TypeError):
        dia_ini, dia_fim = 1, 31

    ma_init = [x for x in (mes_ano.split(",") if isinstance(mes_ano, str) else []) if x in OPCOES["mes_ano"]]
    uf_init = [x for x in (uf.split(",") if isinstance(uf, str) else []) if x in OPCOES["ufs"]]
    mun_val = mun or "Todos"

    return html.Div(
        children=[
            dcc.Store(id="aba1-municipio-selecionado", data=mun_val),
            dcc.Store(id="aba1-combustiveis-selecionados", data=[]),
            html.Div(
                id="aba1-banner-dinamico",
                className="insight-banner",
                children=[
                    html.Div("ANP", className="insight-tag-box"),
                    html.Div(
                        children=[
                            html.Div("Carregando análise...", className="insight-headline"),
                            html.Div("", className="insight-body"),
                        ]
                    ),
                ],
            ),
            html.Div(
                className="dashboard-grid-aba1",
                children=[
                    html.Div(
                        className="left-column-aba1",
                        children=[
                            html.Div(
                                className="filters-row",
                                children=[
                                    html.Div(
                                        className="card",
                                        children=[
                                            html.Label("Mês/Ano", className="filter-label"),
                                            dcc.Dropdown(
                                                id="aba1-filtro-mes-ano",
                                                options=[{"label": x, "value": x} for x in OPCOES["mes_ano"]],
                                                value=ma_init,
                                                multi=True,
                                                placeholder="Todos os meses",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="card",
                                        children=[
                                            html.Label("Localização (UF)", className="filter-label"),
                                            dcc.Dropdown(
                                                id="aba1-filtro-uf",
                                                options=[{"label": x, "value": x} for x in OPCOES["ufs"]],
                                                value=uf_init,
                                                multi=True,
                                                placeholder="Todas as UFs",
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="card",
                                        children=[
                                            html.Label("Período (Dia do Mês)", className="filter-label"),
                                            html.Div(
                                                className="period-inputs",
                                                children=[
                                                    dcc.Input(
                                                        id="aba1-input-dia-ini",
                                                        type="number",
                                                        min=1,
                                                        max=31,
                                                        value=dia_ini,
                                                        className="period-box",
                                                    ),
                                                    dcc.Input(
                                                        id="aba1-input-dia-fim",
                                                        type="number",
                                                        min=1,
                                                        max=31,
                                                        value=dia_fim,
                                                        className="period-box",
                                                    ),
                                                ],
                                            ),
                                            dcc.RangeSlider(
                                                id="aba1-slider-periodo",
                                                min=1,
                                                max=31,
                                                step=1,
                                                value=[dia_ini, dia_fim],
                                                marks={},
                                                tooltip={"placement": "top", "always_visible": False},
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            html.Div(
                                className="kpis-row",
                                children=[
                                    html.Div(
                                        className="kpi-card kpi-card-green",
                                        children=[
                                            html.Div(
                                                children=[
                                                    html.Div("Média de Valor de Venda", className="kpi-title"),
                                                    html.Div(id="aba1-kpi-venda-val", className="kpi-value", children="R$ —"),
                                                ]
                                            ),
                                            dcc.Graph(
                                                id="aba1-spark-venda",
                                                config={"displayModeBar": False},
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        className="kpi-card kpi-card-skyblue",
                                        children=[
                                            html.Div(
                                                children=[
                                                    html.Div(id="aba1-kpi-ref-titulo", className="kpi-title", children="Preço Médio Global"),
                                                    html.Div(id="aba1-kpi-ref-val", className="kpi-value", children="R$ —"),
                                                ]
                                            ),
                                            dcc.Graph(
                                                id="aba1-spark-ref",
                                                config={"displayModeBar": False},
                                            ),
                                        ],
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
                                            html.Span(id="aba1-titulo-grafico-comb", children="Média de Preços por Tipo de Combustível"),
                                            html.Button(
                                                "Limpar seleção",
                                                id="aba1-btn-limpar-comb",
                                                n_clicks=0,
                                                className="pill-btn",
                                                style={"display": "none"},
                                            ),
                                        ],
                                    ),
                                    dcc.Loading(
                                        type="default",
                                        color="#0072B2",
                                        children=dcc.Graph(
                                            id="aba1-grafico-combustiveis",
                                            config={"displayModeBar": False},
                                        ),
                                    ),
                                ],
                            ),
                        ],
                    ),
                    html.Div(
                        className="right-column-aba1",
                        children=[
                            html.Div(
                                className="card",
                                children=[
                                    html.Div(
                                        id="aba1-titulo-tabela-prev",
                                        children="Previsão por Combustível",
                                        className="card-title",
                                        style={"marginBottom": "10px"},
                                    ),
                                    html.Div(id="aba1-tabela-combustiveis", className="styled-table-wrapper"),
                                ],
                            ),
                            html.Div(
                                className="card",
                                style={"flex": "1"},
                                children=[
                                    html.Div(
                                        className="card-title",
                                        style={"marginBottom": "10px"},
                                        children=[
                                            html.Span(id="aba1-titulo-rank-mun", children="Ranking Menor Preço — Municípios"),
                                            html.Button(
                                                "Limpar",
                                                id="aba1-btn-limpar-mun",
                                                n_clicks=0,
                                                className="pill-btn",
                                            ),
                                        ],
                                    ),
                                    dcc.Input(
                                        id="aba1-busca-municipio",
                                        type="text",
                                        placeholder="Buscar município...",
                                        debounce=False,
                                        className="search-input",
                                    ),
                                    html.Div(
                                        style={
                                            "backgroundColor": "#D9DEE4",
                                            "padding": "7px 10px",
                                            "fontWeight": "700",
                                            "fontSize": "12.8px",
                                            "borderRadius": "6px 6px 0 0",
                                            "display": "flex",
                                            "justifyContent": "space-between",
                                        },
                                        children=[
                                            html.Span("Posição / Município"),
                                            html.Span("Preço Médio"),
                                        ],
                                    ),
                                    html.Div(id="aba1-lista-municipios", className="styled-table-wrapper"),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
        ]
    )


@callback(
    Output("aba1-slider-periodo", "value"),
    Output("aba1-input-dia-ini", "value"),
    Output("aba1-input-dia-fim", "value"),
    Input("aba1-slider-periodo", "value"),
    Input("aba1-input-dia-ini", "value"),
    Input("aba1-input-dia-fim", "value"),
    prevent_initial_call=True,
)
def sincronizar_periodo(slider_val, inp_ini, inp_fim):
    if ctx.triggered_id == "aba1-slider-periodo" and slider_val:
        d1, d2 = int(slider_val[0]), int(slider_val[1])
    else:
        d1 = max(1, min(31, int(inp_ini or 1)))
        d2 = max(d1, min(31, int(inp_fim or 31)))
    return [d1, d2], d1, d2


@callback(
    Output("aba1-combustiveis-selecionados", "data"),
    Output("aba1-grafico-combustiveis", "clickData"),
    Input("aba1-grafico-combustiveis", "clickData"),
    Input("aba1-btn-limpar-comb", "n_clicks"),
    State("aba1-combustiveis-selecionados", "data"),
    prevent_initial_call=True,
)
def alternar_combustiveis_clicados(click_data, n_limpar, combs_atuais):
    combs_atuais = list(combs_atuais or [])
    if ctx.triggered_id == "aba1-btn-limpar-comb":
        return [], None
    if click_data and click_data.get("points"):
        clicado = click_data["points"][0].get("y")
        if clicado in combs_atuais:
            combs_atuais.remove(clicado)
        elif clicado:
            combs_atuais.append(clicado)
        return combs_atuais, None
    return combs_atuais, None


@callback(
    Output("aba1-municipio-selecionado", "data"),
    Input({"type": "aba1-item-mun", "index": ALL}, "n_clicks"),
    Input("aba1-btn-limpar-mun", "n_clicks"),
    Input("aba1-filtro-uf", "value"),
    State("aba1-municipio-selecionado", "data"),
    prevent_initial_call=True,
)
def selecionar_municipio(clicks_lista, click_limpar, uf_val, mun_atual):
    trig = ctx.triggered_id
    if trig in ("aba1-btn-limpar-mun", "aba1-filtro-uf"):
        return "Todos"
    if isinstance(trig, dict) and trig.get("type") == "aba1-item-mun":
        if not clicks_lista or sum(c or 0 for c in clicks_lista) == 0:
            return mun_atual
        clicado = trig.get("index")
        return "Todos" if clicado == mun_atual else clicado
    return mun_atual


@callback(
    Output("aba1-banner-dinamico", "children"),
    Output("aba1-kpi-venda-val", "children"),
    Output("aba1-spark-venda", "figure"),
    Output("aba1-kpi-ref-titulo", "children"),
    Output("aba1-kpi-ref-val", "children"),
    Output("aba1-spark-ref", "figure"),
    Output("aba1-titulo-grafico-comb", "children"),
    Output("aba1-btn-limpar-comb", "style"),
    Output("aba1-grafico-combustiveis", "figure"),
    Output("aba1-titulo-tabela-prev", "children"),
    Output("aba1-tabela-combustiveis", "children"),
    Output("aba1-titulo-rank-mun", "children"),
    Output("aba1-lista-municipios", "children"),
    Input("aba1-filtro-mes-ano", "value"),
    Input("aba1-filtro-uf", "value"),
    Input("aba1-municipio-selecionado", "data"),
    Input("aba1-slider-periodo", "value"),
    Input("aba1-combustiveis-selecionados", "data"),
    Input("aba1-busca-municipio", "value"),
)
def atualizar_aba1(meses_anos, ufs, municipio, periodo, combustiveis_ativos, busca_mun):
    dia_ini, dia_fim = int(periodo[0]), int(periodo[1])
    municipio = municipio or "Todos"
    meses_anos = meses_anos or []
    ufs = ufs or []
    combustiveis_ativos = combustiveis_ativos or []

    dados = consultar_recorte_aba1(
        meses_anos, ufs, municipio, dia_ini, dia_fim, combustiveis_ativos, busca_mun
    )
    kpi = dados["kpi"]
    comb_df = dados["combustiveis"]
    tab_df = dados["tabela"]
    loc_df = dados["localidades"]
    spark_df = dados["spark"]

    titulo_insight, corpo_insight = gerar_narrativa_aba1(
        kpi, comb_df, spark_df, loc_df, meses_anos, ufs, municipio, dia_ini, dia_fim, combustiveis_ativos
    )
    banner_children = [
        html.Div("ANP", className="insight-tag-box"),
        html.Div(
            children=[
                html.Div(titulo_insight, className="insight-headline"),
                html.Div(
                    [html.Span("Recomendação", className="insight-badge"), corpo_insight],
                    className="insight-body",
                ),
            ]
        ),
    ]

    media_venda = kpi.get("media_venda")
    kpi1_val = formatar_brl(media_venda, 4)
    fig_spark1 = criar_sparkline(spark_df, "media_venda", "#009E73")

    media_ml = kpi.get("media_prevista_ml")
    if media_ml is not None and not (isinstance(media_ml, float) and media_ml != media_ml):
        kpi2_titulo = "Previsão ML (Próxima Semana)"
        kpi2_val = formatar_brl(float(media_ml), 4)
    else:
        kpi2_titulo = "Preço Médio Global (Brasil)"
        kpi2_val = formatar_brl(dados["media_global"], 4)
    fig_spark2 = criar_sparkline(spark_df, "media_ref", "#56B4E9")

    periodo_fmt = formatar_periodo_mes_ano(meses_anos)
    desc_periodo = (
        f"{periodo_fmt} (dias {dia_ini} a {dia_fim})"
        if periodo_fmt
        else f"2024 a 2026 (dias {dia_ini} a {dia_fim})"
    )
    titulo_grafico = f"Média de Preços por Tipo de Combustível — {desc_periodo}"
    estilo_btn_comb = {"display": "inline-block"} if combustiveis_ativos else {"display": "none"}
    fig_barras = criar_grafico_barras_horizontais(comb_df, combustiveis_ativos)

    titulo_tabela = (
        f"Previsão por Combustível — {periodo_fmt}"
        if periodo_fmt
        else "Previsão por Combustível"
    )

    if tab_df.empty:
        tabela_html = html.Div("Sem registros no recorte.", style={"padding": "12px", "color": "#64748B"})
    else:
        linhas_tab = []
        for _, row in tab_df.iterrows():
            prev_txt = formatar_brl(row["Prev_ML"], 2) if row["Prev_ML"] == row["Prev_ML"] else "—"
            linhas_tab.append(
                html.Tr([
                    html.Td(row["Produto"]),
                    html.Td(int(row["Dia"]), className="num"),
                    html.Td(formatar_brl(row["Valor_Venda"], 2), className="num"),
                    html.Td(prev_txt, className="num"),
                ])
            )
        tabela_html = html.Table(
            className="styled-table",
            children=[
                html.Thead(
                    html.Tr([
                        html.Th("Produto"),
                        html.Th("Dia", className="num"),
                        html.Th("Valor de Venda", className="num"),
                        html.Th("Prev. ML", className="num"),
                    ])
                ),
                html.Tbody(linhas_tab),
            ],
        )

    titulo_rank = (
        f"Ranking Menor Preço — {', '.join(combustiveis_ativos)}"
        if combustiveis_ativos
        else "Ranking Menor Preço — Municípios"
    )

    if loc_df.empty:
        lista_loc_html = html.Div("Nenhum município encontrado.", style={"padding": "12px", "color": "#64748B"})
    else:
        lista_loc_html = [
            html.Div(
                [
                    html.Span([
                        html.Span(f"#{idx + 1}", className="rank-pill"),
                        html.Span(f"{r['municipio']} ({r['uf']})" if not ufs or len(ufs) > 1 else r["municipio"]),
                    ]),
                    html.Span(formatar_brl(r["media_local"], 4), style={"fontWeight": "700"}),
                ],
                id={"type": "aba1-item-mun", "index": r["municipio"]},
                n_clicks=0,
                className="loc-item selected" if r["municipio"] == municipio else "loc-item",
            )
            for idx, r in loc_df.iterrows()
        ]

    return (
        banner_children,
        kpi1_val,
        fig_spark1,
        kpi2_titulo,
        kpi2_val,
        fig_spark2,
        titulo_grafico,
        estilo_btn_comb,
        fig_barras,
        titulo_tabela,
        tabela_html,
        titulo_rank,
        lista_loc_html,
    )