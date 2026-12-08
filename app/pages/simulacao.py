from urllib.parse import urlencode
import dash
from dash import html, dcc, Input, Output, State, callback, ALL, ctx
import plotly.graph_objects as go

from core.database import (
    listar_opcoes_filtros,
    consultar_recorte_simulacao,
)
from core.narrativa import gerar_narrativa_simulacao, formatar_brl

dash.register_page(__name__, path="/simulacao", name="Simulação")

OPCOES = listar_opcoes_filtros()
COMBS_PADRAO = [c for c in ["Gasolina", "Diesel S10"] if c in OPCOES["combustiveis"]] or OPCOES["combustiveis"][:2]
CORES_LINHAS = {
    "Gasolina": "#E69F00",
    "Gasolina Aditivada": "#D55E00",
    "Diesel S10": "#0072B2",
    "Diesel": "#334155",
    "Etanol": "#009E73",
    "GNV": "#CC79A7",
}


def criar_sparkline_simulacao(df_spark) -> go.Figure:
    fig = go.Figure()
    if not df_spark.empty and "custo_semana" in df_spark.columns:
        y_vals = df_spark["custo_semana"].dropna()
        x_vals = list(range(len(y_vals)))
        if len(y_vals) > 0:
            fig.add_trace(
                go.Scatter(
                    x=x_vals,
                    y=y_vals,
                    mode="lines+markers",
                    line={"color": "#E69F00", "width": 3, "shape": "spline"},
                    marker={"size": [0] * (len(y_vals) - 1) + [7], "color": "#E69F00"},
                    fill="tozeroy",
                    fillcolor="rgba(230, 159, 0, 0.16)",
                    hoverinfo="skip",
                )
            )
            ymin, ymax = float(y_vals.min()), float(y_vals.max())
            margem = max((ymax - ymin) * 0.25, 1.0)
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


def criar_grafico_evolucao_simulacao(evolucao_df) -> go.Figure:
    fig = go.Figure()
    if evolucao_df.empty:
        fig.add_annotation(
            text="Selecione ao menos um combustível",
            xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
            font={"size": 14, "color": "#64748B"},
        )
    else:
        for prod in evolucao_df["produto"].unique():
            sub = evolucao_df[evolucao_df["produto"] == prod].sort_values("data_str")
            cor = CORES_LINHAS.get(prod, "#0072B2")
            fig.add_trace(
                go.Scatter(
                    x=sub["data_br"],
                    y=sub["preco_projetado"],
                    mode="lines+markers",
                    name=prod,
                    line={"color": cor, "width": 2.6},
                    marker={"size": 5, "color": cor},
                    hovertemplate=f"<b>{prod}</b><br>Data: %{{x}}<br>Preço Projetado: R$ %{{y:.4f}}/L<extra></extra>",
                )
            )

        fig.update_xaxes(
            showgrid=False,
            tickangle=-25,
            nticks=12,
            tickfont={"size": 11.5, "color": "#334155"},
        )
        fig.update_yaxes(
            title_text="Preço Projetado (R$/L)",
            title_font={"size": 12.5, "color": "#334155"},
            gridcolor="#EDF2F7",
            tickfont={"size": 12, "color": "#334155"},
        )

    fig.update_layout(
        margin={"l": 52, "r": 16, "t": 24, "b": 46},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=295,
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "left", "x": 0},
        hovermode="x unified",
    )
    return fig


def criar_grafico_barras_simulacao(comb_df, barras_ativas: list[str] | None = None) -> go.Figure:
    fig = go.Figure()
    barras_ativas = barras_ativas or []
    if comb_df.empty:
        fig.add_annotation(
            text="Selecione ao menos um combustível",
            xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
            font={"size": 14, "color": "#64748B"},
        )
    else:
        df_plot = comb_df.sort_values("custo_projetado", ascending=True)
        textos = [f"<b>{formatar_brl(v, 2)}</b>" for v in df_plot["custo_projetado"]]
        xmax = max(float(df_plot["custo_projetado"].max()) * 1.28, 10.0)

        cores = [
            "#0072B2" if (not barras_ativas or prod in barras_ativas) else "rgba(0, 114, 178, 0.26)"
            for prod in df_plot["produto"]
        ]

        fig.add_trace(
            go.Bar(
                y=df_plot["produto"],
                x=df_plot["custo_projetado"],
                orientation="h",
                marker={"color": cores},
                text=textos,
                textposition="outside",
                textfont={"size": 13, "color": "#000000"},
                hovertemplate="<b>%{y}</b><br>Custo Projetado: %{text}<extra></extra>",
            )
        )
        fig.update_xaxes(range=[0, xmax], visible=False)
        fig.update_yaxes(tickfont={"size": 13.5, "color": "#1E293B"}, automargin=True)

    fig.update_layout(
        margin={"l": 10, "r": 36, "t": 8, "b": 8},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=240,
        bargap=0.35,
        clickmode="event",
    )
    return fig


def layout(uf=None, d1="1", d2="31", reajuste="0", **kwargs):
    try:
        dia_ini = max(1, min(31, int(d1)))
        dia_fim = max(dia_ini, min(31, int(d2)))
    except (ValueError, TypeError):
        dia_ini, dia_fim = 1, 31

    try:
        reaj_val = max(-30.0, min(50.0, float(reajuste)))
    except (ValueError, TypeError):
        reaj_val = 0.0

    uf_init = [x for x in (uf.split(",") if isinstance(uf, str) else []) if x in OPCOES["ufs"]]
    litros_iniciais = {c: 100.0 for c in OPCOES["combustiveis"]}

    return html.Div(
        children=[
            dcc.Store(id="aba3-municipio-selecionado", data="Todos"),
            dcc.Store(id="aba3-litros-store", data=litros_iniciais),
            dcc.Store(id="aba3-barras-selecionadas", data=[]),
            html.Div(
                id="aba3-banner-dinamico",
                className="insight-banner",
                children=[
                    html.Div("SIM", className="insight-tag-box"),
                    html.Div(
                        children=[
                            html.Div("Calculando cenário...", className="insight-headline"),
                            html.Div("", className="insight-body"),
                        ]
                    ),
                ],
            ),
            html.Div(
                style={
                    "display": "grid",
                    "gridTemplateColumns": "1.1fr 1.35fr 1.35fr 1fr",
                    "gap": "14px",
                    "marginBottom": "14px",
                },
                children=[
                    html.Div(
                        className="card",
                        children=[
                            html.Label("Período (Dias)", className="filter-label"),
                            html.Div(
                                className="period-inputs",
                                children=[
                                    dcc.Input(
                                        id="aba3-input-dia-ini",
                                        type="number",
                                        min=1,
                                        max=31,
                                        value=dia_ini,
                                        className="period-box",
                                    ),
                                    dcc.Input(
                                        id="aba3-input-dia-fim",
                                        type="number",
                                        min=1,
                                        max=31,
                                        value=dia_fim,
                                        className="period-box",
                                    ),
                                ],
                            ),
                            dcc.RangeSlider(
                                id="aba3-slider-periodo",
                                min=1,
                                max=31,
                                step=1,
                                value=[dia_ini, dia_fim],
                                marks=None,
                                tooltip={"placement": "top", "always_visible": False},
                            ),
                        ],
                    ),
                    html.Div(
                        className="kpi-card kpi-card-amber",
                        children=[
                            html.Div(
                                children=[
                                    html.Div(
                                        id="aba3-kpi-custo-titulo",
                                        className="kpi-title",
                                        children="Custo Projetado no Período",
                                    ),
                                    html.Div(id="aba3-kpi-custo-val", className="kpi-value", children="R$ —"),
                                    html.Div(id="aba3-kpi-custo-sub", className="kpi-sub", children=""),
                                ]
                            ),
                            dcc.Graph(
                                id="aba3-spark-custo",
                                config={"displayModeBar": False},
                            ),
                        ],
                    ),
                    html.Div(
                        className="card",
                        children=[
                            html.Label("Reajuste Esperado (%)", className="filter-label"),
                            html.Div(
                                style={"display": "flex", "alignItems": "center", "gap": "6px", "marginBottom": "8px", "flexWrap": "wrap"},
                                children=[
                                    dcc.Input(
                                        id="aba3-input-reajuste",
                                        type="number",
                                        min=-30,
                                        max=50,
                                        step="any",
                                        value=reaj_val,
                                        className="period-box",
                                        style={"width": "72px"},
                                    ),
                                    html.Button("Base (0%)", id="aba3-btn-base", n_clicks=0, className="pill-btn"),
                                    html.Button("Alta (+10%)", id="aba3-btn-alta", n_clicks=0, className="pill-btn"),
                                    html.Button("Meta (-10%)", id="aba3-btn-meta", n_clicks=0, className="pill-btn"),
                                ],
                            ),
                            dcc.Slider(
                                id="aba3-slider-reajuste",
                                min=-30,
                                max=50,
                                step=0.5,
                                value=reaj_val,
                                marks=None,
                                tooltip={"placement": "top", "always_visible": False},
                            ),
                        ],
                    ),
                    html.Div(
                        className="card",
                        children=[
                            html.Label("Localização (UF)", className="filter-label"),
                            dcc.Dropdown(
                                id="aba3-filtro-uf",
                                options=[{"label": x, "value": x} for x in OPCOES["ufs"]],
                                value=uf_init,
                                multi=True,
                                placeholder="Todas as UFs",
                            ),
                        ],
                    ),
                ],
            ),
            html.Div(
                className="card",
                style={"marginBottom": "14px"},
                children=[
                    html.Div(
                        style={"display": "grid", "gridTemplateColumns": "1.15fr 1.85fr", "gap": "16px", "alignItems": "start"},
                        children=[
                            html.Div(
                                children=[
                                    html.Label("Combustíveis na Simulação", className="filter-label"),
                                    dcc.Dropdown(
                                        id="aba3-filtro-combustiveis",
                                        options=[{"label": x, "value": x} for x in OPCOES["combustiveis"]],
                                        value=COMBS_PADRAO,
                                        multi=True,
                                        placeholder="Selecione os combustíveis...",
                                    ),
                                ]
                            ),
                            html.Div(
                                children=[
                                    html.Label(
                                        id="aba3-label-volume-periodo",
                                        children="Volume por Combustível Selecionado (Litros — referente ao período)",
                                        className="filter-label",
                                    ),
                                    html.Div(
                                        id="aba3-container-litros",
                                        style={"display": "flex", "flexWrap": "wrap", "gap": "10px"},
                                    ),
                                ]
                            ),
                        ],
                    )
                ],
            ),
            html.Div(
                style={"display": "grid", "gridTemplateColumns": "1.55fr 1.1fr", "gap": "14px", "alignItems": "start"},
                children=[
                    html.Div(
                        style={"display": "flex", "flexDirection": "column", "gap": "14px"},
                        children=[
                            html.Div(
                                className="card",
                                children=[
                                    html.Div(
                                        "Evolução Semanal do Preço Médio Projetado por Combustível",
                                        className="card-title",
                                        style={"marginBottom": "10px"},
                                    ),
                                    dcc.Loading(
                                        type="default",
                                        color="#0072B2",
                                        children=dcc.Graph(
                                            id="aba3-grafico-evolucao",
                                            config={"displayModeBar": False},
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
                                            html.Span("Média de Gastos Simulados entre os Combustíveis Selecionados"),
                                            html.Button(
                                                "Limpar seleção",
                                                id="aba3-btn-limpar-barras",
                                                n_clicks=0,
                                                className="pill-btn",
                                                style={"display": "none"},
                                            ),
                                        ],
                                    ),
                                    dcc.Graph(
                                        id="aba3-grafico-barras",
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
                                    html.Span("Simulação de Cenários por Município"),
                                    html.Button(
                                        "Limpar",
                                        id="aba3-btn-limpar-mun",
                                        n_clicks=0,
                                        className="pill-btn",
                                    ),
                                ],
                            ),
                            dcc.Input(
                                id="aba3-busca-municipio",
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
                                    "display": "grid",
                                    "gridTemplateColumns": "1.65fr 0.85fr 0.95fr",
                                    "gap": "6px",
                                    "alignItems": "center",
                                },
                                children=[
                                    html.Span("Município"),
                                    html.Span("Preço/L", style={"textAlign": "right"}),
                                    html.Span("Total Período", style={"textAlign": "right"}),
                                ],
                            ),
                            html.Div(
                                id="aba3-lista-municipios",
                                className="styled-table-wrapper",
                                style={"maxHeight": "430px"},
                            ),
                            html.Div(
                                id="aba3-footer-media-municipios",
                                style={
                                    "marginTop": "10px",
                                    "paddingTop": "10px",
                                    "borderTop": "2px solid #D9DEE4",
                                    "display": "flex",
                                    "justifyContent": "space-between",
                                    "fontWeight": "800",
                                    "fontSize": "14px",
                                },
                            ),
                        ],
                    ),
                ],
            ),
        ]
    )


@callback(
    Output("aba3-slider-periodo", "value"),
    Output("aba3-input-dia-ini", "value"),
    Output("aba3-input-dia-fim", "value"),
    Input("aba3-slider-periodo", "value"),
    Input("aba3-input-dia-ini", "value"),
    Input("aba3-input-dia-fim", "value"),
    prevent_initial_call=True,
)
def sincronizar_periodo_aba3(slider_val, inp_ini, inp_fim):
    if ctx.triggered_id == "aba3-slider-periodo" and slider_val:
        d1, d2 = int(slider_val[0]), int(slider_val[1])
    else:
        d1 = max(1, min(31, int(inp_ini or 1)))
        d2 = max(d1, min(31, int(inp_fim or 31)))
    return [d1, d2], d1, d2


@callback(
    Output("aba3-slider-reajuste", "value"),
    Output("aba3-input-reajuste", "value"),
    Input("aba3-slider-reajuste", "value"),
    Input("aba3-input-reajuste", "value"),
    Input("aba3-btn-base", "n_clicks"),
    Input("aba3-btn-alta", "n_clicks"),
    Input("aba3-btn-meta", "n_clicks"),
    prevent_initial_call=True,
)
def sincronizar_reajuste(slider_val, inp_val, n_base, n_alta, n_meta):
    trig = ctx.triggered_id
    if trig == "aba3-btn-base":
        val = 0.0
    elif trig == "aba3-btn-alta":
        val = 10.0
    elif trig == "aba3-btn-meta":
        val = -10.0
    elif trig == "aba3-slider-reajuste":
        val = float(slider_val if slider_val is not None else 0.0)
    else:
        val = max(-30.0, min(50.0, float(inp_val if inp_val is not None else 0.0)))
    return val, val


@callback(
    Output("aba3-litros-store", "data"),
    Input({"type": "aba3-input-litros", "index": ALL}, "value"),
    State({"type": "aba3-input-litros", "index": ALL}, "id"),
    State("aba3-litros-store", "data"),
    prevent_initial_call=True,
)
def atualizar_store_litros(valores, ids, store_atual):
    dados = dict(store_atual or {})
    for val, id_dict in zip(valores, ids):
        comb = id_dict["index"]
        if val is None or val == "":
            dados[comb] = 0.0
        else:
            try:
                num = float(val)
                dados[comb] = max(0.0, num)
            except (ValueError, TypeError):
                dados[comb] = 0.0
    return dados


@callback(
    Output("aba3-container-litros", "children"),
    Input("aba3-filtro-combustiveis", "value"),
    State("aba3-litros-store", "data"),
)
def renderizar_inputs_litros_aba3(combustiveis, store_litros):
    lista = combustiveis or []
    store_litros = store_litros or {}
    if not lista:
        return html.Span("Selecione ao menos um combustível.", style={"color": "#64748B", "fontSize": "13px"})

    itens = []
    for c in lista:
        val_atual = store_litros.get(c, 100.0)
        itens.append(
            html.Div(
                className="volume-pill",
                style={
                    "display": "inline-flex",
                    "alignItems": "center",
                    "gap": "8px",
                    "padding": "6px 12px",
                },
                children=[
                    html.Span(f"{c}:", style={"fontWeight": "700", "fontSize": "13.5px"}),
                    dcc.Input(
                        id={"type": "aba3-input-litros", "index": c},
                        type="number",
                        min=0,
                        step="any",
                        value=val_atual,
                        style={
                            "width": "92px",
                            "minWidth": "92px",
                            "padding": "5px 8px",
                            "border": "1px solid #CBD5E1",
                            "borderRadius": "6px",
                            "fontWeight": "700",
                            "fontSize": "13.5px",
                            "textAlign": "right",
                        },
                    ),
                    html.Span("L", style={"fontSize": "13px", "fontWeight": "600", "color": "#475569"}),
                ],
            )
        )
    return itens


@callback(
    Output("aba3-barras-selecionadas", "data"),
    Output("aba3-grafico-barras", "clickData"),
    Input("aba3-grafico-barras", "clickData"),
    Input("aba3-btn-limpar-barras", "n_clicks"),
    Input("aba3-filtro-combustiveis", "value"),
    State("aba3-barras-selecionadas", "data"),
    prevent_initial_call=True,
)
def alternar_barras_aba3(click_data, n_limpar, combs_dropdown, barras_atuais):
    trig = ctx.triggered_id
    barras_atuais = list(barras_atuais or [])
    combs_dropdown = list(combs_dropdown or [])

    if trig == "aba3-btn-limpar-barras":
        return [], None
    if trig == "aba3-filtro-combustiveis":
        filtradas = [b for b in barras_atuais if b in combs_dropdown]
        return filtradas, None
    if click_data and click_data.get("points"):
        clicado = click_data["points"][0].get("y")
        if clicado in barras_atuais:
            barras_atuais.remove(clicado)
        elif clicado:
            barras_atuais.append(clicado)
        return barras_atuais, None
    return barras_atuais, None


@callback(
    Output("aba3-municipio-selecionado", "data"),
    Input({"type": "aba3-item-mun", "index": ALL}, "n_clicks"),
    Input("aba3-btn-limpar-mun", "n_clicks"),
    Input("aba3-filtro-uf", "value"),
    State("aba3-municipio-selecionado", "data"),
    prevent_initial_call=True,
)
def selecionar_municipio_aba3(clicks_lista, click_limpar, uf_val, mun_atual):
    trig = ctx.triggered_id
    if trig in ("aba3-btn-limpar-mun", "aba3-filtro-uf"):
        return "Todos"
    if isinstance(trig, dict) and trig.get("type") == "aba3-item-mun":
        if not clicks_lista or sum(c or 0 for c in clicks_lista) == 0:
            return mun_atual
        clicado = trig.get("index")
        return "Todos" if clicado == mun_atual else clicado
    return mun_atual


@callback(
    Output("aba3-banner-dinamico", "children"),
    Output("aba3-kpi-custo-titulo", "children"),
    Output("aba3-kpi-custo-val", "children"),
    Output("aba3-kpi-custo-sub", "children"),
    Output("aba3-spark-custo", "figure"),
    Output("aba3-label-volume-periodo", "children"),
    Output("aba3-grafico-evolucao", "figure"),
    Output("aba3-btn-limpar-barras", "style"),
    Output("aba3-grafico-barras", "figure"),
    Output("aba3-lista-municipios", "children"),
    Output("aba3-footer-media-municipios", "children"),
    Input("aba3-filtro-uf", "value"),
    Input("aba3-municipio-selecionado", "data"),
    Input("aba3-slider-periodo", "value"),
    Input("aba3-slider-reajuste", "value"),
    Input("aba3-filtro-combustiveis", "value"),
    Input("aba3-litros-store", "data"),
    Input("aba3-barras-selecionadas", "data"),
    Input("aba3-busca-municipio", "value"),
)
def atualizar_aba3(ufs, municipio, periodo, reajuste_pct, combustiveis, store_litros, barras_selecionadas, busca_mun):
    dia_ini, dia_fim = int(periodo[0]), int(periodo[1])
    qtd_dias = max(1, dia_fim - dia_ini + 1)
    reajuste_pct = float(reajuste_pct or 0.0)
    ufs = ufs or []
    municipio = municipio or "Todos"
    combustiveis = combustiveis or []
    store_litros = store_litros or {}
    barras_selecionadas = [b for b in (barras_selecionadas or []) if b in combustiveis]

    litros_map = {c: max(0.0, float(store_litros.get(c, 100.0))) for c in combustiveis}
    combs_ativos = barras_selecionadas if barras_selecionadas else combustiveis
    litros_ativos_map = {c: litros_map[c] for c in combs_ativos}

    dados_barras = consultar_recorte_simulacao(
        None, ufs, municipio, dia_ini, dia_fim, reajuste_pct, combustiveis, litros_map, busca_mun
    )
    if barras_selecionadas:
        dados = consultar_recorte_simulacao(
            None, ufs, municipio, dia_ini, dia_fim, reajuste_pct, combs_ativos, litros_ativos_map, busca_mun
        )
    else:
        dados = dados_barras

    custo_proj = dados["custo_projetado_total"]
    custo_atual = dados["custo_atual_total"]
    comb_df = dados["combustiveis"]
    evol_df = dados["evolucao"]
    mun_df = dados["municipios"]

    titulo_ins, corpo_ins = gerar_narrativa_simulacao(
        custo_proj, custo_atual, comb_df, ufs, dia_ini, dia_fim, reajuste_pct
    )
    banner_children = [
        html.Div("SIM", className="insight-tag-box"),
        html.Div(
            children=[
                html.Div(titulo_ins, className="insight-headline"),
                html.Div(
                    [html.Span("Simulação de Cenário", className="insight-badge"), corpo_ins],
                    className="insight-body",
                ),
            ]
        ),
    ]

    fator_periodo = qtd_dias / 31.0
    total_litros_periodo = sum(litros_ativos_map.values()) * fator_periodo
    kpi_titulo = f"Custo Projetado ({qtd_dias} {'dia' if qtd_dias == 1 else 'dias'})"
    kpi_val = formatar_brl(custo_proj, 2)
    kpi_sub = f"Dias {dia_ini} a {dia_fim} • {total_litros_periodo:,.1f} L no período • Reajuste {reajuste_pct:+.1f}%.".replace(",", "X").replace(".", ",").replace("X", ".")
    fig_spark = criar_sparkline_simulacao(dados["spark"])

    label_volume = f"Volume por Combustível Selecionado (Litros — período de {qtd_dias} {'dia' if qtd_dias == 1 else 'dias'})"

    fig_evol = criar_grafico_evolucao_simulacao(evol_df)
    estilo_btn_barras = {"display": "inline-block"} if barras_selecionadas else {"display": "none"}
    fig_barras = criar_grafico_barras_simulacao(dados_barras["combustiveis"], barras_selecionadas)

    if not combustiveis:
        lista_mun_html = html.Div("Selecione ao menos um combustível.", style={"padding": "12px", "color": "#64748B"})
        footer_html = [html.Span("Custo Médio entre Municípios"), html.Span("R$ —")]
    elif mun_df.empty:
        lista_mun_html = html.Div("Nenhum município encontrado.", style={"padding": "12px", "color": "#64748B"})
        footer_html = [html.Span("Custo Médio entre Municípios"), html.Span("R$ —")]
    else:
        lista_mun_html = []
        for idx, r in mun_df.iterrows():
            lista_mun_html.append(
                html.Div(
                    id={"type": "aba3-item-mun", "index": r["municipio"]},
                    n_clicks=0,
                    className="loc-item selected" if r["municipio"] == municipio else "loc-item",
                    style={
                        "display": "grid",
                        "gridTemplateColumns": "1.65fr 0.85fr 0.95fr",
                        "alignItems": "center",
                        "gap": "6px",
                        "cursor": "pointer",
                    },
                    children=[
                        html.Span([
                            html.Span(f"#{idx + 1}", className="rank-pill"),
                            html.Span(f"{r['municipio']} ({r['uf']})" if not ufs or len(ufs) > 1 else r["municipio"]),
                        ]),
                        html.Span(formatar_brl(r["preco_medio_proj"], 4), style={"textAlign": "right", "color": "#475569"}),
                        html.Span(formatar_brl(r["custo_total_proj"], 2), style={"textAlign": "right", "fontWeight": "700"}),
                    ],
                )
            )
        media_mun = float(mun_df["custo_total_proj"].mean())
        footer_html = [
            html.Span("Custo Médio entre Municípios"),
            html.Span(formatar_brl(media_mun, 2)),
        ]

    return (
        banner_children,
        kpi_titulo,
        kpi_val,
        kpi_sub,
        fig_spark,
        label_volume,
        fig_evol,
        estilo_btn_barras,
        fig_barras,
        lista_mun_html,
        footer_html,
    )