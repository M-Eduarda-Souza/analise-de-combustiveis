from urllib.parse import unquote
import dash
from dash import html, dcc
import plotly.graph_objects as go
from core.database import consultar_detalhe_caso
from core.narrativa import formatar_brl

dash.register_page(__name__, path_template="/detalhe/<uf>/<municipio>/<produto>", name="Detalhe do Caso")


def layout(uf="PARAIBA", municipio="JOAO PESSOA", produto="Diesel S10", **kwargs):
    uf_dec = unquote(uf)
    mun_dec = unquote(municipio)
    prod_dec = unquote(produto)

    df = consultar_detalhe_caso(uf_dec, mun_dec, prod_dec)

    fig = go.Figure()
    if not df.empty:
        fig.add_trace(
            go.Scatter(
                x=df["data_str"],
                y=df["preco_medio_revenda"],
                mode="lines+markers",
                name="Preço Realizado (ANP)",
                line={"color": "#0072B2", "width": 2.5},
            )
        )
        df_ml = df.dropna(subset=["y_pred_final"])
        if not df_ml.empty:
            fig.add_trace(
                go.Scatter(
                    x=df_ml["data_str"],
                    y=df_ml["y_pred_final"],
                    mode="lines+markers",
                    name="Previsão Modelo ML",
                    line={"color": "#E69F00", "width": 2.5, "dash": "dot"},
                )
            )

    fig.update_layout(
        margin={"l": 40, "r": 20, "t": 20, "b": 40},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis={"title": "R$ / Litro", "gridcolor": "#E2E8F0"},
        legend={"orientation": "h", "y": 1.12},
        height=340,
    )

    ultimo_preco = formatar_brl(df["preco_medio_revenda"].iloc[-1], 4) if not df.empty else "—"
    ultima_prev = formatar_brl(df["y_pred_final"].dropna().iloc[-1], 4) if not df.empty and not df["y_pred_final"].dropna().empty else "—"

    return html.Div(
        children=[
            html.Div(
                className="insight-banner",
                children=[
                    html.Span("🔍", className="insight-icon"),
                    html.Div([
                        html.Div(f"Raio-X Individual: {prod_dec} em {mun_dec} ({uf_dec})", className="insight-headline"),
                        html.Div(
                            f"Último preço observado: {ultimo_preco}/L | Última previsão do modelo: {ultima_prev}/L. "
                            "Esta rota parametrizada permite auditar a aderência histórica e o comportamento local antes de autorizar compras.",
                            className="insight-body",
                        ),
                    ]),
                ],
            ),
            html.Div(
                className="card",
                children=[
                    html.Div(
                        className="card-title",
                        children=[
                            html.Span(f"Série Histórica vs. Previsão ML — {mun_dec}/{uf_dec} ({prod_dec})"),
                            dcc.Link("← Voltar para Análise Geral", href="/", className="detail-link"),
                        ],
                    ),
                    dcc.Graph(figure=fig, config={"displayModeBar": False}),
                ],
            ),
        ]
    )