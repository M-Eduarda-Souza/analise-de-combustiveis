import dash
from dash import html, dcc, Input, Output, State, callback, ALL, ctx
import pandas as pd
import plotly.graph_objects as go

from core.previsao import carregar_previsoes_futuras, PARQUET_PATH


dash.register_page(__name__, path="/previsao", name="Previsão")

try:
    PREVISOES = carregar_previsoes_futuras()
    ERRO_CARGA = None
except Exception as exc:
    PREVISOES = pd.DataFrame()
    ERRO_CARGA = str(exc)


MESES_ORDEM = {
    "Janeiro": 1, "Fevereiro": 2, "Março": 3, "Abril": 4,
    "Maio": 5, "Junho": 6, "Julho": 7, "Agosto": 8,
    "Setembro": 9, "Outubro": 10, "Novembro": 11, "Dezembro": 12,
}


def _fmt_brl(valor, casas=2):
    if valor is None or pd.isna(valor):
        return "—"

    return f"R$ {float(valor):,.{casas}f}".replace(
        ",", "X"
    ).replace(".", ",").replace("X", ".")


def _fmt_pct(valor):
    if valor is None or pd.isna(valor):
        return "—"

    return f"{'+' if valor > 0 else ''}{float(valor):.2f}%".replace(
        ".", ","
    )


def _fmt_litros(valor):
    return f"{float(valor):,.2f} L".replace(
        ",", "X"
    ).replace(".", ",").replace("X", ".")


def _mes_ano(data):
    data = pd.Timestamp(data)
    return f"{list(MESES_ORDEM)[data.month - 1]}/{data.year}"


def _ordenar_meses(valores):
    def chave(item):
        mes, ano = item.split("/")
        return int(ano), MESES_ORDEM.get(mes, 0)

    return sorted(set(valores), key=chave)


def _meses_previstos_fora_da_base():
    if PREVISOES.empty:
        return []

    meses_previstos = set(
        PREVISOES["mes_ano"].dropna().astype(str)
    )

    meses_base = set()

    if PARQUET_PATH.exists():
        try:
            datas_base = pd.read_parquet(
                PARQUET_PATH,
                columns=["data_inicial"]
            )

            datas_base["data_inicial"] = pd.to_datetime(
                datas_base["data_inicial"],
                errors="coerce"
            )

            meses_base = {
                _mes_ano(data)
                for data in datas_base["data_inicial"].dropna().drop_duplicates()
            }

        except Exception:
            meses_base = set()

    return _ordenar_meses(
        meses_previstos - meses_base
    )


def _kpi(titulo, valor, subtitulo, classe):
    return html.Div(
        className=f"kpi-card {classe}",
        children=html.Div([
            html.Div(titulo, className="kpi-title"),
            html.Div(valor, className="kpi-value"),
            html.Div(subtitulo, className="kpi-sub"),
        ]),
    )


def _customdata(df):
    return df[
        ["uf_fmt", "municipio_fmt", "produto_curto"]
    ].to_numpy().tolist()


def _layout_grafico(fig, altura, margem):
    fig.update_layout(
        height=altura,
        margin=margem,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#1E293B"},
        hovermode="closest",
        clickmode="event+select",
        autosize=True,
    )

    fig.update_xaxes(
        showgrid=False,
        zeroline=False
    )

    fig.update_yaxes(
        showgrid=False,
        zeroline=False
    )

    return fig


def _grafico_comparacao(df):
    fig = go.Figure()

    if df.empty:
        fig.add_annotation(
            text="Sem previsões para os filtros selecionados",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
        )

        return _layout_grafico(
            fig,
            430,
            {"l": 30, "r": 85, "t": 35, "b": 35}
        )

    top = df.sort_values(
        "preco_previsto",
        ascending=False
    ).head(20).copy()

    top["rotulo"] = top.apply(
        lambda r: (
            f"{r['municipio_fmt']} "
            f"({r['uf_fmt']}) — {r['produto_curto']}"
        ),
        axis=1
    )

    top = top.sort_values(
        "preco_previsto",
        ascending=True
    )

    custom = _customdata(top)

    fig.add_trace(go.Bar(
        name="Preço observado",
        y=top["rotulo"],
        x=top["preco_atual"],
        orientation="h",
        marker={"color": "#56B4E9"},
        text=[
            _fmt_brl(v, 4)
            for v in top["preco_atual"]
        ],
        textposition="outside",
        cliponaxis=False,
        customdata=custom,
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Preço observado: R$ %{x:.4f}/L<br>"
            "UF: %{customdata[0]}"
            "<extra></extra>"
        ),
    ))

    fig.add_trace(go.Bar(
        name="Preço previsto",
        y=top["rotulo"],
        x=top["preco_previsto"],
        orientation="h",
        marker={"color": "#E69F00"},
        text=[
            _fmt_brl(v, 4)
            for v in top["preco_previsto"]
        ],
        textposition="outside",
        cliponaxis=False,
        customdata=custom,
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Preço previsto: R$ %{x:.4f}/L<br>"
            "UF: %{customdata[0]}"
            "<extra></extra>"
        ),
    ))

    fig.update_layout(
        barmode="group",
        bargap=0.28,
        legend={
            "orientation": "h",
            "y": 1.08,
            "x": 0
        },
        yaxis={
            "title": None,
            "automargin": True,
            "autorange": "reversed"
        },
        xaxis={
            "title": None,
            "showticklabels": False,
            "showgrid": False,
            "zeroline": False
        },
    )

    return _layout_grafico(
        fig,
        max(430, 42 * len(top)),
        {"l": 210, "r": 95, "t": 55, "b": 25}
    )


def _grafico_variacao(df, tipo="barra"):
    fig = go.Figure()

    if df.empty:
        fig.add_annotation(
            text="Sem previsões para os filtros selecionados",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
        )

        return _layout_grafico(
            fig,
            400,
            {"l": 40, "r": 50, "t": 30, "b": 45}
        )

    top = df.sort_values(
        "retorno_previsto_pct",
        ascending=False
    ).head(20).copy()

    top["rotulo"] = top.apply(
        lambda r: (
            f"{r['municipio_fmt']} "
            f"({r['uf_fmt']}) — {r['produto_curto']}"
        ),
        axis=1
    )

    custom = _customdata(top)

    if tipo == "linha":
        fig.add_trace(go.Scatter(
            x=top["rotulo"],
            y=top["retorno_previsto_pct"],
            mode="lines+markers+text",
            line={
                "color": "#D55E00",
                "width": 2.5
            },
            marker={
                "size": 9,
                "color": "#D55E00"
            },
            text=[
                _fmt_pct(v)
                for v in top["retorno_previsto_pct"]
            ],
            textposition="top center",
            customdata=custom,
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Variação prevista: %{y:.2f}%<br>"
                "UF: %{customdata[0]}"
                "<extra></extra>"
            ),
            name="Variação prevista",
        ))

        fig.update_xaxes(
            title=None,
            tickangle=-35,
            automargin=True
        )

        fig.update_yaxes(
            title="Variação prevista (%)",
            ticksuffix="%"
        )

        altura = max(420, 27 * len(top) + 170)
        margem = {
            "l": 65,
            "r": 45,
            "t": 55,
            "b": 150
        }

    else:
        top = top.sort_values(
            "retorno_previsto_pct",
            ascending=True
        )

        custom = _customdata(top)

        fig.add_trace(go.Bar(
            x=top["retorno_previsto_pct"],
            y=top["rotulo"],
            orientation="h",
            marker={"color": "#D55E00"},
            text=[
                _fmt_pct(v)
                for v in top["retorno_previsto_pct"]
            ],
            textposition="outside",
            cliponaxis=False,
            customdata=custom,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Variação prevista: %{x:.2f}%<br>"
                "UF: %{customdata[0]}"
                "<extra></extra>"
            ),
            name="Variação prevista",
        ))

        fig.update_xaxes(
            title=None,
            showticklabels=False
        )

        fig.update_yaxes(
            title=None,
            automargin=True,
            autorange="reversed"
        )

        altura = max(420, 38 * len(top))
        margem = {
            "l": 210,
            "r": 85,
            "t": 35,
            "b": 25
        }

    return _layout_grafico(
        fig,
        altura,
        margem
    )


def _tabela_previsoes(df, litros_por_combustivel):
    if df.empty:
        return html.Div(
            "Nenhuma previsão encontrada para os filtros selecionados.",
            style={
                "padding": "12px",
                "color": "#64748B"
            },
        )

    linhas = []
    ordenado = df.sort_values(
        "preco_previsto",
        ascending=False
    )

    for _, r in ordenado.iterrows():
        litros = litros_por_combustivel.get(
            r["produto_curto"],
            0.0
        )

        gasto = (
            _fmt_brl(float(r["preco_previsto"]) * litros)
            if litros > 0
            else "Informe os litros"
        )

        linhas.append(html.Tr([
            html.Td(r["municipio_fmt"]),
            html.Td(r["uf_fmt"]),
            html.Td(r["produto_curto"]),
            html.Td(
                pd.Timestamp(r["data_base"]).strftime("%d/%m/%Y"),
                className="num"
            ),
            html.Td(
                pd.Timestamp(r["data_previsao"]).strftime("%d/%m/%Y"),
                className="num"
            ),
            html.Td(
                _fmt_brl(r["preco_atual"], 4),
                className="num"
            ),
            html.Td(
                _fmt_brl(r["preco_previsto"], 4),
                className="num"
            ),
            html.Td(
                _fmt_pct(r["retorno_previsto_pct"]),
                className="num"
            ),
            html.Td(
                _fmt_litros(litros) if litros > 0 else "—",
                className="num"
            ),
            html.Td(
                gasto,
                className="num"
            ),
        ]))

    return html.Div(
        className="styled-table-wrapper",
        children=html.Table(
            className="styled-table",
            children=[
                html.Thead(html.Tr([
                    html.Th("Município"),
                    html.Th("UF"),
                    html.Th("Combustível"),
                    html.Th("Data-base", className="num"),
                    html.Th("Data prevista", className="num"),
                    html.Th("Preço observado", className="num"),
                    html.Th("Preço previsto", className="num"),
                    html.Th("Variação", className="num"),
                    html.Th("Litros", className="num"),
                    html.Th("Gasto estimado", className="num"),
                ])),
                html.Tbody(linhas),
            ]
        ),
    )


def layout(**kwargs):
    tem_dados = not PREVISOES.empty

    data_min = (
        PREVISOES["data_previsao"].min().date().isoformat()
        if tem_dados
        else None
    )

    data_max = (
        PREVISOES["data_previsao"].max().date().isoformat()
        if tem_dados
        else None
    )

    meses_futuros = (
        _meses_previstos_fora_da_base()
        if tem_dados
        else []
    )

    combustiveis = (
        sorted(PREVISOES["produto_curto"].dropna().unique().tolist())
        if tem_dados
        else []
    )

    ufs = (
        sorted(PREVISOES["uf_fmt"].dropna().unique().tolist())
        if tem_dados
        else []
    )

    municipios = (
        sorted(PREVISOES["municipio_fmt"].dropna().unique().tolist())
        if tem_dados
        else []
    )

    combustivel_padrao = (
        ["Gasolina"]
        if "Gasolina" in combustiveis
        else combustiveis[:1]
    )

    return html.Div(children=[
        dcc.Store(id="prev-filtros-graficos"),

        html.Div(
            className="insight-banner",
            children=[
                html.Div("ML", className="insight-tag-box"),

                html.Div(children=[
                    html.Div(
                        "Previsão de Preços e Gastos",
                        className="insight-headline"
                    ),

                    html.Div(
                        "Estimativas para a próxima observação semanal, "
                        "geradas pelo modelo treinado. Os preços observados "
                        "são referências da base ANP, não cotações em tempo real.",
                        className="insight-body",
                    ),

                    html.Div(
                        id="prev-info-base",
                        style={
                            "fontSize": "12px",
                            "color": "#64748B",
                            "marginTop": "5px"
                        }
                    ),
                ]),
            ],
        ),

        html.Div(
            className="card",
            style={"marginBottom": "16px"},
            children=[
                html.Div(
                    "Filtros da previsão",
                    className="card-title"
                ),

                html.Div(
                    style={
                        "display": "grid",
                        "gridTemplateColumns": "repeat(auto-fit, minmax(250px, 1fr))",
                        "gap": "14px",
                        "alignItems": "end",
                    },
                    children=[
                        html.Div([
                            html.Label(
                                "Período previsto",
                                className="filter-label"
                            ),

                            dcc.DatePickerRange(
                                id="prev-filtro-datas",
                                start_date=data_min,
                                end_date=data_max,
                                min_date_allowed=data_min,
                                max_date_allowed=data_max,
                                display_format="DD/MM/YYYY",
                                start_date_placeholder_text="Data inicial",
                                end_date_placeholder_text="Data final",
                                minimum_nights=0,
                                style={"width": "100%"},
                                className="prev-date-picker",
                            ),
                        ]),

                        html.Div([
                            html.Label(
                                "Mês/Ano fora da base",
                                className="filter-label"
                            ),

                            dcc.Dropdown(
                                id="prev-filtro-mes",
                                options=[
                                    {"label": m, "value": m}
                                    for m in meses_futuros
                                ],
                                value=[],
                                multi=True,
                                placeholder="Todos os meses previstos",
                                clearable=True,
                                disabled=not bool(meses_futuros),
                            ),
                        ]),

                        html.Div([
                            html.Label(
                                "Combustível",
                                className="filter-label"
                            ),

                            dcc.Dropdown(
                                id="prev-filtro-comb",
                                options=[
                                    {"label": c, "value": c}
                                    for c in combustiveis
                                ],
                                value=combustivel_padrao,
                                multi=True,
                                placeholder="Selecione um ou mais combustíveis",
                                clearable=True,
                            ),
                        ]),

                        html.Div([
                            html.Label(
                                "UF",
                                className="filter-label"
                            ),

                            dcc.Dropdown(
                                id="prev-filtro-uf",
                                options=[
                                    {"label": u, "value": u}
                                    for u in ufs
                                ],
                                value=[],
                                multi=True,
                                placeholder="Todas as UFs",
                                clearable=True,
                            ),
                        ]),

                        html.Div([
                            html.Label(
                                "Município",
                                className="filter-label"
                            ),

                            dcc.Dropdown(
                                id="prev-filtro-municipio",
                                options=[
                                    {"label": m, "value": m}
                                    for m in municipios
                                ],
                                value=[],
                                multi=True,
                                placeholder="Todos os municípios",
                                clearable=True,
                            ),
                        ]),
                    ],
                ),

                html.Div([
                    html.Label(
                        "Litros planejados por combustível",
                        className="filter-label",
                        style={"marginTop": "15px"}
                    ),

                    html.Div(
                        "Selecione os combustíveis acima. Depois, informe "
                        "a quantidade de litros para cada um.",
                        className="card-subtitle",
                    ),

                    html.Div(
                        id="prev-litros-container",
                        className="litros-grid"
                    ),
                ]),
            ],
        ),

        html.Div(
            id="prev-aviso",
            style={"marginBottom": "14px"}
        ),

        html.Div(
            id="prev-kpis",
            className="kpis-row",
            style={"marginBottom": "16px"}
        ),

        html.Div(
            className="card",
            style={"marginBottom": "16px"},
            children=[
                html.Div(
                    "Preço observado x preço previsto por município",
                    className="card-title"
                ),

                html.Div(
                    "Gráfico de barras horizontais. Clique em uma barra "
                    "para filtrar a página pelo município e combustível correspondentes.",
                    className="card-subtitle",
                ),

                dcc.Graph(
                    id="prev-grafico-comparacao",
                    config={
                        "displayModeBar": False,
                        "responsive": True
                    },
                    style={"width": "100%"},
                ),
            ],
        ),

        html.Div(
            className="card",
            style={"marginBottom": "16px"},
            children=[
                html.Div(
                    style={
                        "display": "flex",
                        "justifyContent": "space-between",
                        "alignItems": "center",
                        "gap": "12px",
                        "flexWrap": "wrap"
                    },
                    children=[
                        html.Div(
                            "Maiores variações previstas",
                            className="card-title"
                        ),

                        dcc.RadioItems(
                            id="prev-tipo-variacao",
                            options=[
                                {"label": "Barras", "value": "barra"},
                                {"label": "Linhas", "value": "linha"}
                            ],
                            value="barra",
                            inline=True,
                            labelStyle={
                                "display": "inline-block",
                                "marginLeft": "12px",
                                "fontSize": "13px"
                            },
                        ),
                    ],
                ),

                html.Div(
                    "Alterne entre barras e linhas. Clique em um ponto "
                    "ou barra para aplicar o município e o combustível como filtros.",
                    className="card-subtitle",
                ),

                dcc.Graph(
                    id="prev-grafico-variacao",
                    config={
                        "displayModeBar": False,
                        "responsive": True
                    },
                    style={"width": "100%"},
                ),
            ],
        ),

        html.Div(
            className="card",
            children=[
                html.Div(
                    "Ranking e gasto estimado por município",
                    className="card-title"
                ),

                html.Div(
                    "Cada linha é um cenário alternativo de abastecimento "
                    "naquela localidade. O gasto usa os litros informados "
                    "para o combustível da linha; municípios diferentes "
                    "não são somados entre si.",
                    className="card-subtitle",
                ),

                html.Div(id="prev-tabela"),
            ],
        ),
    ])


@callback(
    Output("prev-filtro-municipio", "options"),
    Output("prev-filtro-municipio", "value"),
    Input("prev-filtro-uf", "value"),
    State("prev-filtro-municipio", "value"),
)
def atualizar_opcoes_municipios(ufs_selecionadas, municipios_atuais):
    if PREVISOES.empty:
        return [], []

    df = PREVISOES

    if ufs_selecionadas:
        df = df[df["uf_fmt"].isin(ufs_selecionadas)]

    disponiveis = sorted(
        df["municipio_fmt"].dropna().unique().tolist()
    )

    valor_atual = [
        m for m in (municipios_atuais or [])
        if m in disponiveis
    ]

    opcoes = [
        {"label": m, "value": m}
        for m in disponiveis
    ]

    return opcoes, valor_atual


@callback(
    Output("prev-litros-container", "children"),
    Input("prev-filtro-comb", "value"),
    State(
        {"type": "prev-litros-input", "combustivel": ALL},
        "value"
    ),
    State(
        {"type": "prev-litros-input", "combustivel": ALL},
        "id"
    ),
)
def montar_campos_litros(
    combustiveis_selecionados,
    valores_atuais,
    ids_atuais
):
    if PREVISOES.empty:
        return []

    combustiveis = list(combustiveis_selecionados or [])
    if not combustiveis:
        return [
            html.Span(
                "Nenhum combustível selecionado.",
                style={"fontSize": "12.5px", "color": "#64748B"},
            )
        ]

    valores = {}

    for valor, identificador in zip(
        valores_atuais or [],
        ids_atuais or []
    ):
        combustivel = identificador.get("combustivel")

        if combustivel:
            valores[combustivel] = valor

    return [
        html.Div(
            className="litro-chip",
            children=[
                html.Label(combustivel),

                dcc.Input(
                    id={
                        "type": "prev-litros-input",
                        "combustivel": combustivel
                    },
                    type="number",
                    min=0,
                    step="any",
                    value=valores.get(combustivel),
                    debounce=True,
                    placeholder="Litros",
                    style={"width": "115px"},
                ),
            ],
        )
        for combustivel in combustiveis
    ]


@callback(
    Output(
        "prev-filtro-comb",
        "value",
        allow_duplicate=True
    ),

    Output(
        "prev-filtro-uf",
        "value",
        allow_duplicate=True
    ),

    Output(
        "prev-filtro-municipio",
        "value",
        allow_duplicate=True
    ),

    Input("prev-grafico-comparacao", "clickData"),
    Input("prev-grafico-variacao", "clickData"),

    prevent_initial_call=True,
)
def filtrar_pelos_graficos(
    click_comparacao,
    click_variacao
):
    dados = (
        click_comparacao
        if ctx.triggered_id == "prev-grafico-comparacao"
        else click_variacao
    )

    if not dados or not dados.get("points"):
        return (
            dash.no_update,
            dash.no_update,
            dash.no_update
        )

    custom = dados["points"][0].get("customdata")

    if not custom or len(custom) < 3:
        return (
            dash.no_update,
            dash.no_update,
            dash.no_update
        )

    uf, municipio, combustivel = custom[:3]

    return (
        [combustivel],
        [uf],
        [municipio]
    )


@callback(
    Output("prev-info-base", "children"),
    Output("prev-aviso", "children"),
    Output("prev-kpis", "children"),
    Output("prev-grafico-comparacao", "figure"),
    Output("prev-grafico-variacao", "figure"),
    Output("prev-tabela", "children"),

    Input("prev-filtro-datas", "start_date"),
    Input("prev-filtro-datas", "end_date"),
    Input("prev-filtro-mes", "value"),
    Input("prev-filtro-comb", "value"),
    Input("prev-filtro-uf", "value"),
    Input("prev-filtro-municipio", "value"),

    Input(
        {"type": "prev-litros-input", "combustivel": ALL},
        "value"
    ),

    Input(
        {"type": "prev-litros-input", "combustivel": ALL},
        "id"
    ),

    Input("prev-tipo-variacao", "value"),
)
def atualizar_previsao(
    data_ini,
    data_fim,
    meses,
    combustiveis,
    ufs,
    municipios,
    litros_valores,
    litros_ids,
    tipo_grafico
):
    fig_vazia = _layout_grafico(
        go.Figure(),
        400,
        {"l": 30, "r": 30, "t": 20, "b": 20}
    )

    if ERRO_CARGA:
        mensagem = html.Div(
            f"Não foi possível carregar as previsões: {ERRO_CARGA}. "
            "Verifique os arquivos do modelo e da base consolidada.",
            className="card",
            style={
                "borderLeft": "5px solid #D55E00",
                "color": "#7F1D1D"
            },
        )

        return (
            "",
            mensagem,
            [],
            fig_vazia,
            fig_vazia,
            html.Div()
        )

    df = PREVISOES.copy()

    combustiveis_lista = list(combustiveis or [])
    if not combustiveis_lista:
        aviso = html.Div(
            "Nenhum combustível selecionado. Selecione ao menos um combustível no filtro acima para visualizar as previsões.",
            className="card",
            style={"color": "#64748B"},
        )
        df_vazio = df.iloc[0:0]
        return (
            "",
            aviso,
            [],
            _grafico_comparacao(df_vazio),
            _grafico_variacao(df_vazio, tipo_grafico),
            _tabela_previsoes(df_vazio, {}),
        )

    if data_ini:
        df = df[
            df["data_previsao"] >= pd.to_datetime(data_ini)
        ]

    if data_fim:
        df = df[
            df["data_previsao"] <= pd.to_datetime(data_fim)
        ]

    if meses:
        df = df[
            df["mes_ano"].isin(meses)
        ]

    df = df[
        df["produto_curto"].isin(combustiveis_lista)
    ]

    if ufs:
        df = df[
            df["uf_fmt"].isin(ufs)
        ]

    if municipios:
        df = df[
            df["municipio_fmt"].isin(municipios)
        ]

    litros_por_combustivel = {}

    for valor, identificador in zip(
        litros_valores or [],
        litros_ids or []
    ):
        combustivel = identificador.get("combustivel")

        try:
            quantidade = (
                float(valor)
                if valor not in (None, "")
                else 0.0
            )
        except (TypeError, ValueError):
            quantidade = 0.0

        litros_por_combustivel[combustivel] = max(
            0.0,
            quantidade
        )

    if df.empty:
        aviso = html.Div(
            "Não existem previsões para a combinação de filtros "
            "selecionada. Amplie o período ou remova algum filtro.",
            className="card",
            style={"color": "#64748B"},
        )

        return (
            "",
            aviso,
            [],
            _grafico_comparacao(df),
            _grafico_variacao(df, tipo_grafico),
            _tabela_previsoes(df, litros_por_combustivel)
        )

    data_base_min = (
        pd.to_datetime(df["data_base"])
        .min()
        .strftime("%d/%m/%Y")
    )

    data_base_max = (
        pd.to_datetime(df["data_base"])
        .max()
        .strftime("%d/%m/%Y")
    )

    datas_previstas = pd.to_datetime(
        df["data_previsao"]
    )

    metodos = ", ".join(
        sorted(df["modelo_utilizado"].unique())
    )

    info_base = (
        f"Dados de referência: {data_base_min} a {data_base_max} | "
        f"Datas previstas: {datas_previstas.min():%d/%m/%Y} "
        f"a {datas_previstas.max():%d/%m/%Y} | "
        f"Método: {metodos}"
    )

    preco_atual_medio = float(
        df["preco_atual"].mean()
    )

    preco_previsto_medio = float(
        df["preco_previsto"].mean()
    )

    variacao_media = (
        (preco_previsto_medio / preco_atual_medio) - 1.0
    ) * 100.0 if preco_atual_medio > 0 else 0.0

    gasto_total = 0.0
    combustiveis_com_litros = []

    for combustivel, litros in litros_por_combustivel.items():
        if litros <= 0:
            continue

        sub = df[
            df["produto_curto"] == combustivel
        ]

        if not sub.empty:
            gasto_total += (
                float(sub["preco_previsto"].mean()) * litros
            )

            combustiveis_com_litros.append(
                combustivel
            )

    gasto_txt = (
        _fmt_brl(gasto_total)
        if combustiveis_com_litros
        else "Informe os litros"
    )

    if combustiveis_com_litros:
        litros_txt = ", ".join(
            f"{combustivel}: "
            f"{_fmt_litros(litros_por_combustivel[combustivel])}"
            for combustivel in combustiveis_com_litros
        )

        subtitulo_gasto = (
            "Estimativa pela média das localidades selecionadas: "
            f"{litros_txt}"
        )

    else:
        subtitulo_gasto = (
            "Informe os litros para cada combustível selecionado"
        )

    kpis = [
        _kpi(
            "Preço observado médio",
            _fmt_brl(preco_atual_medio, 4),
            "Últimos valores disponíveis na ANP",
            "kpi-card-skyblue"
        ),

        _kpi(
            "Preço médio previsto",
            _fmt_brl(preco_previsto_medio, 4),
            "Estimativa gerada pelo modelo treinado",
            "kpi-card-green"
        ),

        _kpi(
            "Gasto estimado",
            gasto_txt,
            subtitulo_gasto,
            "kpi-card-amber"
        ),

        _kpi(
            "Variação média prevista",
            _fmt_pct(variacao_media),
            "Em relação ao preço observado médio",
            "kpi-card-orange"
        ),
    ]

    aviso = html.Div(
        (
            f"Foram encontradas {len(df):,} previsões no recorte. "
            "O gasto estimado usa a média dos preços previstos nas "
            "localidades filtradas. Cada município na tabela representa "
            "uma alternativa de abastecimento; os municípios não são "
            "somados entre si."
        ).replace(",", "."),

        style={
            "padding": "10px 13px",
            "backgroundColor": "#FFFFFF",
            "border": "1px solid #E4E9F0",
            "borderRadius": "10px",
            "fontSize": "12.5px",
            "color": "#475569",
        },
    )

    return (
        info_base,
        aviso,
        kpis,
        _grafico_comparacao(df),
        _grafico_variacao(df, tipo_grafico),
        _tabela_previsoes(
            df,
            litros_por_combustivel
        ),
    )