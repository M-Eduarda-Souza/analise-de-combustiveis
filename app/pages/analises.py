import calendar
from datetime import date, datetime, timedelta
from urllib.parse import parse_qs
import dash
from dash import html, dcc, Input, Output, State, ALL, ctx
import pandas as pd
import plotly.graph_objects as go

from core.database import (
    MESES_PT,
    MESES_PT_INV,
    NOMES_CURTOS,
    excluir_abastecimento_usuario,
    excluir_relatorio_gerado,
    inserir_abastecimento_usuario,
    listar_abastecimentos_usuario,
    listar_relatorios_gerados,
    listar_responsaveis_usuario,
    listar_todos_meses_anos_disponiveis,
    listar_todos_municipios_com_custom,
    mes_ano_anterior,
    obter_relatorio_por_id,
    registrar_relatorio_gerado,
)
from core.pdf_relatorio import gerar_pdf_relatorio_bytes

dash.register_page(__name__, path="/analises", name="Análises")

PRODUTOS_OPCOES = list(NOMES_CURTOS.values())
DIAS_SEMANA_CAB = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]

# Paleta Okabe-Ito acessível
COR_AZUL = "#0072B2"
COR_LARANJA = "#E69F00"
COR_VERDE = "#009E73"
COR_AZUL_CLARO = "#56B4E9"
COR_VERMELHO = "#D55E00"
COR_ROXO = "#CC79A7"
COR_CINZA = "#64748B"


def _fmt_rs(valor: float) -> str:
    v = float(valor or 0.0)
    sinal = "-" if v < 0 else ""
    v_abs = abs(v)
    inteiro, dec = f"{v_abs:,.2f}".split(".")
    inteiro = inteiro.replace(",", ".")
    return f"{sinal}R$ {inteiro},{dec}"


def _fmt_num(valor: float, casas: int = 2) -> str:
    v = float(valor or 0.0)
    inteiro, dec = f"{v:,.{casas}f}".split(".")
    inteiro = inteiro.replace(",", ".")
    return f"{inteiro},{dec}"


def _fmt_pct(valor: float) -> str:
    v = float(valor or 0.0)
    sinal = "+" if v > 0 else ""
    return f"{sinal}{_fmt_num(v, 1)}%"


def _data_iso_para_br(data_iso: str | None) -> str:
    if not data_iso:
        return ""
    try:
        return datetime.strptime(str(data_iso)[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return str(data_iso)


def _mes_ano_para_ano_mes(mes_ano: str) -> tuple[int, int]:
    hoje = date.today()
    if not mes_ano or "/" not in mes_ano:
        return hoje.year, hoje.month
    partes = mes_ano.split("/", 1)
    m_idx = MESES_PT_INV.get(partes[0].strip().lower(), hoje.month)
    try:
        ano = int(partes[1].strip())
    except ValueError:
        ano = hoje.year
    return ano, m_idx


def _intervalo_semana_anterior(d_ini_iso: str, d_fim_iso: str) -> tuple[str, str]:
    try:
        dt_ini = datetime.strptime(d_ini_iso[:10], "%Y-%m-%d").date()
        dt_fim = datetime.strptime(d_fim_iso[:10], "%Y-%m-%d").date()
    except Exception:
        hoje = date.today()
        dt_fim = hoje - timedelta(days=7)
        dt_ini = dt_fim - timedelta(days=6)
        return dt_ini.isoformat(), dt_fim.isoformat()

    if dt_fim < dt_ini:
        dt_ini, dt_fim = dt_fim, dt_ini
    duracao = (dt_fim - dt_ini).days + 1
    comp_fim = dt_ini - timedelta(days=1)
    comp_ini = comp_fim - timedelta(days=duracao - 1)
    return comp_ini.isoformat(), comp_fim.isoformat()


def _construir_barra_superior(aba_ativa: str, dia_selecionado_iso: str | None = None) -> html.Div:
    botoes = [
        dcc.Link(
            "Calendário",
            href="/analises?aba=inicio",
            style={
                "padding": "8px 15px",
                "borderRadius": "8px",
                "textDecoration": "none",
                "fontWeight": "700",
                "fontSize": "13px",
                "backgroundColor": COR_AZUL if aba_ativa == "inicio" else "#F1F5F9",
                "color": "#FFFFFF" if aba_ativa == "inicio" else "#1E293B",
                "border": f"1px solid {COR_AZUL if aba_ativa == 'inicio' else '#CBD5E1'}",
            },
        )
    ]

    if aba_ativa == "inserir" and dia_selecionado_iso:
        botoes.append(
            html.Span(
                f"Inserir Dados • {_data_iso_para_br(dia_selecionado_iso)}",
                style={
                    "padding": "8px 15px",
                    "borderRadius": "8px",
                    "fontWeight": "700",
                    "fontSize": "13px",
                    "backgroundColor": COR_AZUL,
                    "color": "#FFFFFF",
                    "border": f"1px solid {COR_AZUL}",
                },
            )
        )

    return html.Div(
        className="card",
        style={
            "marginBottom": "16px",
            "display": "flex",
            "justifyContent": "space-between",
            "alignItems": "center",
            "flexWrap": "wrap",
            "gap": "12px",
        },
        children=[
            html.Div(
                children=[
                    html.Div(
                        "Análises e Controle de Abastecimento",
                        style={"fontSize": "18px", "fontWeight": "800", "color": "#000000"},
                    ),
                    html.Div(
                        "Gerencie abastecimentos no calendário, gere relatórios diários, semanais ou mensais e compare períodos.",
                        style={"fontSize": "12.5px", "color": "#475569"},
                    ),
                ]
            ),
            html.Div(
                style={"display": "flex", "gap": "8px", "flexWrap": "wrap"},
                children=botoes,
            ),
        ],
    )


def _render_aba_calendario() -> html.Div:
    hoje = date.today()
    mes_ano_padrao = f"{MESES_PT[hoje.month]}/{hoje.year}"
    opcoes_meses = [{"label": m, "value": m} for m in listar_todos_meses_anos_disponiveis()]
    responsaveis = [{"label": "Todos os responsáveis", "value": "Todos"}] + [
        {"label": r, "value": r} for r in listar_responsaveis_usuario()
    ]

    inicio_sem_padrao = (hoje - timedelta(days=6)).isoformat()
    fim_sem_padrao = hoje.isoformat()

    return html.Div(
        style={"display": "grid", "gridTemplateColumns": "1.65fr 1fr", "gap": "16px", "alignItems": "start"},
        children=[
            html.Div(
                style={"display": "flex", "flexDirection": "column", "gap": "16px"},
                children=[
                    html.Div(
                        className="card",
                        children=[
                            html.Div(
                                style={
                                    "display": "flex",
                                    "justifyContent": "space-between",
                                    "alignItems": "center",
                                    "flexWrap": "wrap",
                                    "gap": "10px",
                                    "marginBottom": "12px",
                                },
                                children=[
                                    html.Div(
                                        children=[
                                            html.Div("Calendário de Abastecimentos", className="card-title"),
                                            html.Div(
                                                "Clique em um dia para consultar os gastos, inserir dados daquele dia ou abrir o relatório.",
                                                className="card-subtitle",
                                                style={"marginBottom": "0"},
                                            ),
                                        ]
                                    ),
                                    html.Div(
                                        style={"display": "flex", "gap": "8px", "alignItems": "center", "flexWrap": "wrap"},
                                        children=[
                                            dcc.Dropdown(
                                                id="cal-drop-mes-ano",
                                                options=opcoes_meses,
                                                value=mes_ano_padrao,
                                                clearable=False,
                                                style={"width": "175px", "fontSize": "13px"},
                                            ),
                                            dcc.Dropdown(
                                                id="cal-drop-quem",
                                                options=responsaveis,
                                                value="Todos",
                                                clearable=False,
                                                style={"width": "185px", "fontSize": "13px"},
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            html.Div(id="cal-grade-container"),
                        ],
                    ),
                    html.Div(id="cal-detalhe-dia-card", className="card"),
                ],
            ),
            html.Div(
                style={"display": "flex", "flexDirection": "column", "gap": "16px"},
                children=[
                    html.Div(
                        className="card",
                        style={"borderLeft": f"5px solid {COR_AZUL}"},
                        children=[
                            html.Div("Relatório do Mês", className="card-title"),
                            html.Div(
                                "Selecione qualquer mês e ano para gerar o consolidado mensal com comparativo.",
                                className="card-subtitle",
                            ),
                            html.Div(
                                style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "8px", "marginBottom": "10px"},
                                children=[
                                    html.Div(
                                        children=[
                                            html.Label("Mês / Ano", className="filter-label", style={"fontSize": "12px"}),
                                            dcc.Dropdown(
                                                id="drop-rel-mes-ano",
                                                options=opcoes_meses,
                                                value=mes_ano_padrao,
                                                clearable=False,
                                                searchable=True,
                                                placeholder="Escolha mês/ano...",
                                                style={"fontSize": "13px"},
                                            ),
                                        ]
                                    ),
                                    html.Div(
                                        children=[
                                            html.Label("Responsável", className="filter-label", style={"fontSize": "12px"}),
                                            dcc.Dropdown(
                                                id="drop-rel-mes-quem",
                                                options=responsaveis,
                                                value="Todos",
                                                clearable=False,
                                                style={"fontSize": "13px"},
                                            ),
                                        ]
                                    ),
                                ],
                            ),
                            html.Button(
                                "Gerar Relatório do Mês",
                                id="btn-gerar-rel-mes",
                                n_clicks=0,
                                style={
                                    "width": "100%",
                                    "padding": "9px 14px",
                                    "backgroundColor": COR_AZUL,
                                    "color": "#FFFFFF",
                                    "border": "none",
                                    "borderRadius": "8px",
                                    "fontWeight": "700",
                                    "fontSize": "13px",
                                    "cursor": "pointer",
                                },
                            ),
                            html.Div(id="feedback-gerar-rel-mes", style={"marginTop": "8px", "fontSize": "12.5px"}),
                        ],
                    ),
                    html.Div(
                        className="card",
                        style={"borderLeft": f"5px solid {COR_VERDE}"},
                        children=[
                            html.Div("Relatório da Semana (Período)", className="card-title"),
                            html.Div(
                                "Escolha a data inicial e final (de dia tal a dia tal) para gerar e comparar a semana.",
                                className="card-subtitle",
                            ),
                            html.Div(
                                style={"display": "flex", "flexDirection": "column", "gap": "8px", "marginBottom": "10px"},
                                children=[
                                    html.Div(
                                        children=[
                                            html.Label("Intervalo de Datas", className="filter-label", style={"fontSize": "12px"}),
                                            dcc.DatePickerRange(
                                                id="range-rel-semana",
                                                start_date=inicio_sem_padrao,
                                                end_date=fim_sem_padrao,
                                                display_format="DD/MM/YYYY",
                                                start_date_placeholder_text="Data inicial",
                                                end_date_placeholder_text="Data final",
                                            ),
                                        ]
                                    ),
                                    html.Div(
                                        children=[
                                            html.Label("Responsável", className="filter-label", style={"fontSize": "12px"}),
                                            dcc.Dropdown(
                                                id="drop-rel-sem-quem",
                                                options=responsaveis,
                                                value="Todos",
                                                clearable=False,
                                                style={"fontSize": "13px"},
                                            ),
                                        ]
                                    ),
                                ],
                            ),
                            html.Button(
                                "Gerar Relatório da Semana",
                                id="btn-gerar-rel-semana",
                                n_clicks=0,
                                style={
                                    "width": "100%",
                                    "padding": "9px 14px",
                                    "backgroundColor": COR_VERDE,
                                    "color": "#FFFFFF",
                                    "border": "none",
                                    "borderRadius": "8px",
                                    "fontWeight": "700",
                                    "fontSize": "13px",
                                    "cursor": "pointer",
                                },
                            ),
                            html.Div(id="feedback-gerar-rel-semana", style={"marginTop": "8px", "fontSize": "12.5px"}),
                        ],
                    ),
                    html.Div(
                        className="card",
                        children=[
                            html.Div("Últimos Relatórios Gerados", className="card-title"),
                            html.Div(
                                "Abra, baixe em PDF ou exclua os relatórios gerados.",
                                className="card-subtitle",
                            ),
                            html.Div(id="lista-ultimos-relatorios-container"),
                        ],
                    ),
                ],
            ),
        ],
    )


def _render_aba_inserir(data_inicial_iso: str) -> html.Div:
    hoje_iso = data_inicial_iso[:10]
    municipios = listar_todos_municipios_com_custom()
    opcoes_mun = [{"label": m["label"], "value": m["value"]} for m in municipios]
    valor_mun_padrao = "João Pessoa" if any(m["value"] == "João Pessoa" for m in municipios) else (
        opcoes_mun[0]["value"] if opcoes_mun else None
    )

    return html.Div(
        style={"display": "grid", "gridTemplateColumns": "1.05fr 1.45fr", "gap": "16px", "alignItems": "start"},
        children=[
            html.Div(
                className="card",
                children=[
                    html.Div(f"Registrar Abastecimento ({_data_iso_para_br(hoje_iso)})", className="card-title"),
                    html.Div(
                        "Preencha os dados do abastecimento. O preço de referência ANP é calculado automaticamente.",
                        className="card-subtitle",
                    ),
                    html.Div(
                        style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "10px", "marginBottom": "10px"},
                        children=[
                            html.Div(
                                children=[
                                    html.Label("Data do Abastecimento", className="filter-label", style={"fontSize": "12px"}),
                                    dcc.DatePickerSingle(
                                        id="input-data-abastecimento",
                                        date=hoje_iso,
                                        display_format="DD/MM/YYYY",
                                    ),
                                ]
                            ),
                            html.Div(
                                children=[
                                    html.Label("Combustível", className="filter-label", style={"fontSize": "12px"}),
                                    dcc.Dropdown(
                                        id="drop-produto-abastecimento",
                                        options=[{"label": p, "value": p} for p in PRODUTOS_OPCOES],
                                        value="Gasolina",
                                        clearable=False,
                                        style={"fontSize": "13px"},
                                    ),
                                ]
                            ),
                        ],
                    ),
                    html.Div(
                        style={"marginBottom": "10px"},
                        children=[
                            html.Label("Município (base ANP ou cadastrado)", className="filter-label", style={"fontSize": "12px"}),
                            dcc.Dropdown(
                                id="drop-municipio-abastecimento",
                                options=opcoes_mun,
                                value=valor_mun_padrao,
                                placeholder="Selecione o município...",
                                searchable=True,
                                clearable=True,
                                style={"fontSize": "13px"},
                            ),
                        ],
                    ),
                    html.Div(
                        style={"display": "grid", "gridTemplateColumns": "1.3fr 0.7fr", "gap": "8px", "marginBottom": "10px"},
                        children=[
                            dcc.Input(
                                id="input-municipio-novo",
                                type="text",
                                placeholder="Ou digite um novo município (opcional)",
                                className="search-input",
                                style={"marginBottom": "0"},
                            ),
                            dcc.Input(
                                id="input-uf-novo",
                                type="text",
                                placeholder="UF (ex: Paraíba)",
                                className="search-input",
                                style={"marginBottom": "0"},
                            ),
                        ],
                    ),
                    html.Div(
                        style={"display": "grid", "gridTemplateColumns": "1fr 1fr 1fr", "gap": "10px", "marginBottom": "12px"},
                        children=[
                            html.Div(
                                children=[
                                    html.Label("Litros (L)", className="filter-label", style={"fontSize": "12px"}),
                                    dcc.Input(
                                        id="input-litros-abastecimento",
                                        type="number",
                                        min=0.1,
                                        step=0.01,
                                        placeholder="Ex: 35.5",
                                        className="search-input",
                                        style={"marginBottom": "0"},
                                    ),
                                ]
                            ),
                            html.Div(
                                children=[
                                    html.Label("Valor Pago (R$)", className="filter-label", style={"fontSize": "12px"}),
                                    dcc.Input(
                                        id="input-valor-abastecimento",
                                        type="number",
                                        min=0.1,
                                        step=0.01,
                                        placeholder="Ex: 215.00",
                                        className="search-input",
                                        style={"marginBottom": "0"},
                                    ),
                                ]
                            ),
                            html.Div(
                                children=[
                                    html.Label("Responsável", className="filter-label", style={"fontSize": "12px"}),
                                    dcc.Input(
                                        id="input-quem-abastecimento",
                                        type="text",
                                        value="Pessoal",
                                        placeholder="Ex: Pessoal / Frota",
                                        className="search-input",
                                        style={"marginBottom": "0"},
                                    ),
                                ]
                            ),
                        ],
                    ),
                    html.Button(
                        "Salvar Abastecimento",
                        id="btn-salvar-abastecimento",
                        n_clicks=0,
                        style={
                            "width": "100%",
                            "padding": "10px 14px",
                            "backgroundColor": COR_VERDE,
                            "color": "#FFFFFF",
                            "border": "none",
                            "borderRadius": "8px",
                            "fontWeight": "700",
                            "fontSize": "13.5px",
                            "cursor": "pointer",
                            "marginBottom": "10px",
                        },
                    ),
                    html.Div(
                        style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "8px"},
                        children=[
                            html.Button(
                                "Ir para Relatório do Dia",
                                id="btn-ir-relatorio-inserir",
                                n_clicks=0,
                                style={
                                    "padding": "9px 12px",
                                    "backgroundColor": COR_AZUL,
                                    "color": "#FFFFFF",
                                    "border": "none",
                                    "borderRadius": "8px",
                                    "fontWeight": "700",
                                    "fontSize": "12.5px",
                                    "cursor": "pointer",
                                },
                            ),
                            html.Button(
                                "Baixar Relatório do Dia (PDF)",
                                id="btn-baixar-pdf-inserir",
                                n_clicks=0,
                                style={
                                    "padding": "9px 12px",
                                    "backgroundColor": "#FFFFFF",
                                    "color": COR_AZUL,
                                    "border": f"1.5px solid {COR_AZUL}",
                                    "borderRadius": "8px",
                                    "fontWeight": "700",
                                    "fontSize": "12.5px",
                                    "cursor": "pointer",
                                },
                            ),
                        ],
                    ),
                    html.Div(id="feedback-inserir-abastecimento", style={"marginTop": "10px", "fontSize": "12.5px"}),
                ],
            ),
            html.Div(
                className="card",
                children=[
                    html.Div(
                        style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "marginBottom": "8px"},
                        children=[
                            html.Div(
                                children=[
                                    html.Div("Abastecimentos Lançados", className="card-title"),
                                    html.Div(
                                        "Ao excluir todos os lançamentos de um dia/período, o relatório correspondente é removido automaticamente.",
                                        className="card-subtitle",
                                        style={"marginBottom": "0"},
                                    ),
                                ]
                            ),
                            dcc.Checklist(
                                id="chk-filtrar-apenas-dia-inserir",
                                options=[{"label": " Mostrar apenas a data selecionada", "value": "SIM"}],
                                value=[],
                                style={"fontSize": "12.5px", "fontWeight": "600", "color": "#1E293B"},
                            ),
                        ],
                    ),
                    html.Div(id="tabela-abastecimentos-inserir"),
                ],
            ),
        ],
    )


def _render_aba_relatorios(rel_id: int | None, data_param: str | None) -> html.Div:
    rel_info = obter_relatorio_por_id(rel_id) if rel_id else None
    hoje_iso = date.today().isoformat()

    if rel_info:
        tipo_rel = str(rel_info.get("tipo_relatorio") or "mensal")
        mes_ano_rel = str(rel_info.get("mes_ano") or f"{MESES_PT[date.today().month]}/{date.today().year}")
        d_ini_rel = str(rel_info.get("data_ini") or "")
        d_fim_rel = str(rel_info.get("data_fim") or "")
        quem_rel = str(rel_info.get("quem_filtro") or "Todos")
        dia_ref_inicial = (data_param or rel_info.get("data_ref") or d_fim_rel or hoje_iso)[:10]
        titulo_rel = str(rel_info.get("titulo") or "Relatório de Abastecimento")
    else:
        dia_ref_inicial = (data_param or hoje_iso)[:10]
        dt_ref = datetime.strptime(dia_ref_inicial, "%Y-%m-%d").date()
        tipo_rel = "diario" if data_param else "mensal"
        mes_ano_rel = f"{MESES_PT[dt_ref.month]}/{dt_ref.year}"
        d_ini_rel = (dt_ref - timedelta(days=6)).isoformat()
        d_fim_rel = dt_ref.isoformat()
        quem_rel = "Todos"
        titulo_rel = (
            f"Relatório Diário — {dt_ref.strftime('%d/%m/%Y')}"
            if tipo_rel == "diario"
            else f"Relatório Mensal — {mes_ano_rel}"
        )

    opcoes_meses = [{"label": m, "value": m} for m in listar_todos_meses_anos_disponiveis()]
    mes_comp_padrao = mes_ano_anterior(mes_ano_rel) or mes_ano_rel
    if not any(o["value"] == mes_comp_padrao for o in opcoes_meses) and opcoes_meses:
        mes_comp_padrao = opcoes_meses[-1]["value"]

    sem_comp_ini, sem_comp_fim = _intervalo_semana_anterior(
        d_ini_rel or dia_ref_inicial,
        d_fim_rel or dia_ref_inicial,
    )

    responsaveis = [{"label": "Todos", "value": "Todos"}] + [
        {"label": r, "value": r} for r in listar_responsaveis_usuario()
    ]

    return html.Div(
        children=[
            dcc.Store(
                id="store-contexto-relatorio",
                data={
                    "rel_id": rel_id,
                    "tipo": tipo_rel,
                    "mes_ano": mes_ano_rel,
                    "data_ini": d_ini_rel,
                    "data_fim": d_fim_rel,
                    "titulo": titulo_rel,
                },
            ),
            html.Div(
                className="card",
                style={"marginBottom": "16px", "borderLeft": f"6px solid {COR_AZUL}"},
                children=[
                    html.Div(
                        style={
                            "display": "flex",
                            "justifyContent": "space-between",
                            "alignItems": "center",
                            "flexWrap": "wrap",
                            "gap": "12px",
                        },
                        children=[
                            html.Div(
                                children=[
                                    html.Div(
                                        id="rel-titulo-cabecalho",
                                        children=titulo_rel,
                                        style={"fontSize": "17.5px", "fontWeight": "800", "color": "#000000"},
                                    ),
                                    html.Div(
                                        id="rel-subtitulo-cabecalho",
                                        style={"fontSize": "12.5px", "color": "#475569", "marginTop": "2px"},
                                    ),
                                ]
                            ),
                            html.Div(
                                style={"display": "flex", "gap": "10px", "alignItems": "flex-end", "flexWrap": "wrap"},
                                children=[
                                    html.Div(
                                        children=[
                                            html.Label(
                                                "Dia de Referência",
                                                className="filter-label",
                                                style={"fontSize": "12px", "marginBottom": "4px"},
                                            ),
                                            dcc.DatePickerSingle(
                                                id="rel-dia-referencia",
                                                date=dia_ref_inicial,
                                                display_format="DD/MM/YYYY",
                                            ),
                                        ]
                                    ),
                                    html.Div(
                                        children=[
                                            html.Label(
                                                "Responsável",
                                                className="filter-label",
                                                style={"fontSize": "12px", "marginBottom": "4px"},
                                            ),
                                            dcc.Dropdown(
                                                id="rel-filtro-quem",
                                                options=responsaveis,
                                                value=quem_rel if any(r["value"] == quem_rel for r in responsaveis) else "Todos",
                                                clearable=False,
                                                style={"width": "155px", "fontSize": "13px"},
                                            ),
                                        ]
                                    ),
                                    html.Div(
                                        children=[
                                            html.Label(
                                                "Combustível",
                                                className="filter-label",
                                                style={"fontSize": "12px", "marginBottom": "4px"},
                                            ),
                                            dcc.Dropdown(
                                                id="rel-filtro-comb",
                                                options=[{"label": "Todos", "value": "Todos"}]
                                                + [{"label": p, "value": p} for p in PRODUTOS_OPCOES],
                                                value="Todos",
                                                clearable=False,
                                                style={"width": "165px", "fontSize": "13px"},
                                            ),
                                        ]
                                    ),
                                    html.Button(
                                        "Baixar Relatório (PDF)",
                                        id="btn-baixar-pdf-relatorio",
                                        n_clicks=0,
                                        style={
                                            "padding": "9px 16px",
                                            "backgroundColor": COR_AZUL,
                                            "color": "#FFFFFF",
                                            "border": "none",
                                            "borderRadius": "8px",
                                            "fontWeight": "700",
                                            "fontSize": "13px",
                                            "cursor": "pointer",
                                            "height": "38px",
                                        },
                                    ),
                                ],
                            ),
                        ],
                    )
                ],
            ),
            html.Div(id="rel-kpis-atuais-container", style={"marginBottom": "16px"}),
            html.Div(
                id="rel-secao-comparativo-wrapper",
                style={"display": "block" if tipo_rel in ("mensal", "semanal") else "none", "marginBottom": "16px"},
                children=[
                    html.Div(
                        className="card",
                        style={"borderLeft": f"6px solid {COR_LARANJA}", "marginBottom": "16px"},
                        children=[
                            html.Div(
                                style={
                                    "display": "flex",
                                    "justifyContent": "space-between",
                                    "alignItems": "center",
                                    "flexWrap": "wrap",
                                    "gap": "12px",
                                },
                                children=[
                                    html.Div(
                                        children=[
                                            html.Div(
                                                "Comparativo de Evolução: Período Atual vs. Período Selecionado",
                                                className="card-title",
                                            ),
                                            html.Div(
                                                "Compare a evolução de gastos, preço médio (R$/L) e consumo por tipo de combustível.",
                                                className="card-subtitle",
                                                style={"marginBottom": "0"},
                                            ),
                                        ]
                                    ),
                                    html.Div(
                                        style={"display": "block" if tipo_rel == "mensal" else "none"},
                                        children=[
                                            html.Label(
                                                "Comparar com o Mês / Ano:",
                                                className="filter-label",
                                                style={"fontSize": "12px", "marginBottom": "4px"},
                                            ),
                                            dcc.Dropdown(
                                                id="rel-comp-mes-ano",
                                                options=opcoes_meses,
                                                value=mes_comp_padrao,
                                                clearable=False,
                                                searchable=True,
                                                style={"width": "195px", "fontSize": "13px"},
                                            ),
                                        ],
                                    ),
                                    html.Div(
                                        style={"display": "block" if tipo_rel == "semanal" else "none"},
                                        children=[
                                            html.Label(
                                                "Comparar com a Semana / Período:",
                                                className="filter-label",
                                                style={"fontSize": "12px", "marginBottom": "4px"},
                                            ),
                                            dcc.DatePickerRange(
                                                id="rel-comp-semana-range",
                                                start_date=sem_comp_ini,
                                                end_date=sem_comp_fim,
                                                display_format="DD/MM/YYYY",
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    html.Div(id="rel-comparativo-conteudo"),
                ],
            ),
            html.Div(id="rel-detalhamento-atual-container"),
        ],
    )


def layout(**kwargs):
    return html.Div(
        children=[
            dcc.Store(id="store-analises-refresh", data=0),
            dcc.Store(id="store-dia-calendario-sel", data=None),
            dcc.Store(id="store-confirmar-excluir-rel", data=None),
            dcc.Download(id="download-pdf-inserir"),
            dcc.Download(id="download-pdf-relatorio"),
            dcc.Download(id="download-pdf-lista-rel"),
            html.Div(id="analises-barra-superior"),
            html.Div(id="analises-conteudo-dinamico"),
        ]
    )


@dash.callback(
    Output("analises-barra-superior", "children"),
    Output("analises-conteudo-dinamico", "children"),
    Input("url-principal", "pathname"),
    Input("url-principal", "search"),
    State("store-dia-calendario-sel", "data"),
)
def rotear_aba_analises(pathname: str, search: str, dia_store: str | None):
    if (pathname or "/") != "/analises":
        return dash.no_update, dash.no_update

    params = parse_qs((search or "").lstrip("?"))
    aba = (params.get("aba") or ["inicio"])[0]
    if aba not in ("inicio", "inserir", "relatorios"):
        aba = "inicio"

    rel_id_raw = (params.get("rel_id") or [None])[0]
    rel_id = int(rel_id_raw) if rel_id_raw and str(rel_id_raw).isdigit() else None
    data_param = (params.get("data") or [None])[0]

    if aba == "inserir":
        dia_inserir = (data_param or dia_store or date.today().isoformat())[:10]
        return _construir_barra_superior("inserir", dia_inserir), _render_aba_inserir(dia_inserir)

    if aba == "relatorios":
        return _construir_barra_superior("relatorios", None), _render_aba_relatorios(rel_id, data_param)

    return _construir_barra_superior("inicio", None), _render_aba_calendario()


# ==============================================================================
# CALLBACKS DA ABA CALENDÁRIO
# ==============================================================================
@dash.callback(
    Output("cal-grade-container", "children"),
    Input("cal-drop-mes-ano", "value"),
    Input("cal-drop-quem", "value"),
    Input("store-dia-calendario-sel", "data"),
    Input("store-analises-refresh", "data"),
)
def renderizar_grade_calendario(mes_ano: str, quem: str, dia_sel: str | None, _refresh):
    ano, mes = _mes_ano_para_ano_mes(mes_ano)
    df_mes = listar_abastecimentos_usuario(mes_ano=mes_ano, quem=quem)
    gastos_por_dia = {}
    qtd_por_dia = {}
    if not df_mes.empty:
        grp = df_mes.groupby("data_str", as_index=False).agg(
            total=("valor_pago_total", "sum"),
            qtd=("id", "count"),
        )
        for _, r in grp.iterrows():
            gastos_por_dia[str(r["data_str"])] = float(r["total"])
            qtd_por_dia[str(r["data_str"])] = int(r["qtd"])

    cabecalho = html.Div(
        style={"display": "grid", "gridTemplateColumns": "repeat(7, 1fr)", "gap": "6px", "marginBottom": "6px"},
        children=[
            html.Div(
                d,
                style={
                    "textAlign": "center",
                    "fontWeight": "700",
                    "fontSize": "12px",
                    "color": "#475569",
                    "padding": "4px 0",
                },
            )
            for d in DIAS_SEMANA_CAB
        ],
    )

    semanas = calendar.monthcalendar(ano, mes)
    celulas = []
    for sem in semanas:
        for dia_num in sem:
            if dia_num == 0:
                celulas.append(
                    html.Div(
                        style={
                            "minHeight": "66px",
                            "borderRadius": "8px",
                            "backgroundColor": "#F8FAFC",
                            "border": "1px dashed #E2E8F0",
                        }
                    )
                )
            else:
                d_iso = f"{ano:04d}-{mes:02d}-{dia_num:02d}"
                gasto = gastos_por_dia.get(d_iso, 0.0)
                qtd = qtd_por_dia.get(d_iso, 0)
                selecionado = dia_sel == d_iso

                bg = COR_AZUL if selecionado else ("#E6F4EA" if qtd > 0 else "#FFFFFF")
                cor_texto = "#FFFFFF" if selecionado else "#0F172A"
                cor_sub = "#E0F2FE" if selecionado else (COR_VERDE if qtd > 0 else "#94A3B8")

                celulas.append(
                    html.Button(
                        id={"type": "btn-dia-calendario", "date": d_iso},
                        n_clicks=0,
                        style={
                            "minHeight": "66px",
                            "padding": "6px 8px",
                            "borderRadius": "8px",
                            "border": f"2px solid {COR_AZUL if selecionado else ('#86EFAC' if qtd > 0 else '#E2E8F0')}",
                            "backgroundColor": bg,
                            "color": cor_texto,
                            "display": "flex",
                            "flexDirection": "column",
                            "justifyContent": "space-between",
                            "alignItems": "flex-start",
                            "cursor": "pointer",
                            "textAlign": "left",
                        },
                        children=[
                            html.Span(f"{dia_num:02d}", style={"fontWeight": "800", "fontSize": "13.5px"}),
                            html.Span(
                                _fmt_rs(gasto) if qtd > 0 else "Sem registro",
                                style={"fontSize": "11px", "fontWeight": "700" if qtd > 0 else "500", "color": cor_sub},
                            ),
                        ],
                    )
                )

    grade = html.Div(
        style={"display": "grid", "gridTemplateColumns": "repeat(7, 1fr)", "gap": "6px"},
        children=celulas,
    )
    return html.Div([cabecalho, grade])


@dash.callback(
    Output("store-dia-calendario-sel", "data"),
    Output("url-principal", "search", allow_duplicate=True),
    Input({"type": "btn-dia-calendario", "date": ALL}, "n_clicks"),
    prevent_initial_call=True,
)
def selecionar_dia_calendario(n_clicks_list):
    if not any(n_clicks_list or []):
        return dash.no_update, dash.no_update
    triggered = ctx.triggered_id
    if isinstance(triggered, dict) and "date" in triggered:
        dia_iso = str(triggered["date"])[:10]
        return dia_iso, f"?aba=inserir&data={dia_iso}"
    return dash.no_update, dash.no_update


@dash.callback(
    Output("cal-detalhe-dia-card", "children"),
    Input("store-dia-calendario-sel", "data"),
    Input("cal-drop-quem", "value"),
    Input("store-analises-refresh", "data"),
)
def atualizar_detalhe_dia_calendario(dia_sel: str | None, quem: str, _refresh):
    if not dia_sel:
        return html.Div(
            children=[
                html.Div("Nenhum dia selecionado", className="card-title"),
                html.Div(
                    "Clique em qualquer dia no calendário acima para consultar os registros e liberar a inserção de dados daquela data.",
                    className="card-subtitle",
                    style={"marginBottom": "0"},
                ),
            ]
        )

    dia_iso = str(dia_sel)[:10]
    dia_br = _data_iso_para_br(dia_iso)
    df_dia = listar_abastecimentos_usuario(data_str=dia_iso, quem=quem)

    if df_dia.empty:
        return html.Div(
            style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "flexWrap": "wrap", "gap": "10px"},
            children=[
                html.Div(
                    children=[
                        html.Div(f"Dia {dia_br} — Nenhum abastecimento registrado", className="card-title"),
                        html.Div("Insira os dados deste dia clicando ao lado.", className="card-subtitle", style={"marginBottom": "0"}),
                    ]
                ),
                dcc.Link(
                    "Inserir Dados do Dia",
                    href=f"/analises?aba=inserir&data={dia_iso}",
                    style={
                        "padding": "8px 14px",
                        "backgroundColor": COR_VERDE,
                        "color": "#FFFFFF",
                        "borderRadius": "8px",
                        "textDecoration": "none",
                        "fontWeight": "700",
                        "fontSize": "12.5px",
                    },
                ),
            ],
        )

    total_pago = float(df_dia["valor_pago_total"].sum())
    total_litros = float(df_dia["litros"].sum())
    linhas = [
        html.Tr(
            [
                html.Td(r["produto_curto"]),
                html.Td(r["municipio_fmt"]),
                html.Td(f"{_fmt_num(r['litros'], 2)} L", className="num"),
                html.Td(_fmt_rs(r["valor_pago_total"]), className="num"),
                html.Td(r["quem_abasteceu"]),
            ]
        )
        for _, r in df_dia.iterrows()
    ]

    return html.Div(
        children=[
            html.Div(
                style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "flexWrap": "wrap", "gap": "10px", "marginBottom": "10px"},
                children=[
                    html.Div(
                        children=[
                            html.Div(f"Resumo do Dia {dia_br}", className="card-title"),
                            html.Div(
                                f"Total: {_fmt_rs(total_pago)} | Volume: {_fmt_num(total_litros, 2)} L ({len(df_dia)} registro(s))",
                                className="card-subtitle",
                                style={"marginBottom": "0"},
                            ),
                        ]
                    ),
                    html.Div(
                        style={"display": "flex", "gap": "8px"},
                        children=[
                            dcc.Link(
                                "Inserir Dados do Dia",
                                href=f"/analises?aba=inserir&data={dia_iso}",
                                style={
                                    "padding": "7px 12px",
                                    "backgroundColor": COR_VERDE,
                                    "color": "#FFFFFF",
                                    "borderRadius": "8px",
                                    "textDecoration": "none",
                                    "fontWeight": "700",
                                    "fontSize": "12px",
                                },
                            ),
                            html.Button(
                                "Abrir Relatório do Dia",
                                id="btn-abrir-rel-dia-cal",
                                n_clicks=0,
                                style={
                                    "padding": "7px 14px",
                                    "backgroundColor": COR_AZUL,
                                    "color": "#FFFFFF",
                                    "border": "none",
                                    "borderRadius": "8px",
                                    "fontWeight": "700",
                                    "fontSize": "12px",
                                    "cursor": "pointer",
                                },
                            ),
                        ],
                    ),
                ],
            ),
            html.Div(
                className="styled-table-wrapper",
                children=[
                    html.Table(
                        className="styled-table",
                        children=[
                            html.Thead(
                                html.Tr(
                                    [
                                        html.Th("Combustível"),
                                        html.Th("Município"),
                                        html.Th("Litros", className="num"),
                                        html.Th("Valor Pago", className="num"),
                                        html.Th("Responsável"),
                                    ]
                                )
                            ),
                            html.Tbody(linhas),
                        ],
                    )
                ],
            ),
        ]
    )


@dash.callback(
    Output("url-principal", "search", allow_duplicate=True),
    Output("feedback-gerar-rel-mes", "children"),
    Output("feedback-gerar-rel-semana", "children"),
    Input("btn-gerar-rel-mes", "n_clicks"),
    Input("btn-gerar-rel-semana", "n_clicks"),
    State("drop-rel-mes-ano", "value"),
    State("drop-rel-mes-quem", "value"),
    State("range-rel-semana", "start_date"),
    State("range-rel-semana", "end_date"),
    State("drop-rel-sem-quem", "value"),
    prevent_initial_call=True,
)
def gerar_relatorio_mes_ou_semana(
    n_mes, n_sem, mes_ano, quem_mes, sem_ini, sem_fim, quem_sem
):
    trig = ctx.triggered_id
    if trig == "btn-gerar-rel-mes" and n_mes:
        if not mes_ano:
            return dash.no_update, html.Span("Selecione um Mês/Ano.", style={"color": COR_VERMELHO, "fontWeight": "600"}), dash.no_update

        df_m = listar_abastecimentos_usuario(mes_ano=mes_ano, quem=quem_mes)
        if df_m.empty:
            msg = html.Span(
                f"Não há abastecimentos registrados em {mes_ano} ({quem_mes}). Insira registros primeiro.",
                style={"color": COR_VERMELHO, "fontWeight": "600"},
            )
            return dash.no_update, msg, dash.no_update

        max_data = str(df_m["data_str"].max())
        dia_br = _data_iso_para_br(max_data)
        titulo = f"Relatório Mensal — {mes_ano} (Dia ref. {dia_br})"
        rel_id = registrar_relatorio_gerado(
            titulo=titulo,
            mes_ano=mes_ano,
            data_ref=max_data,
            quem_filtro=quem_mes or "Todos",
            total_pago=float(df_m["valor_pago_total"].sum()),
            total_esperado_anp=float(df_m["valor_esperado_anp"].sum()),
            qtd_registros=len(df_m),
            tipo_relatorio="mensal",
        )
        return f"?aba=relatorios&rel_id={rel_id}&data={max_data}", "", dash.no_update

    if trig == "btn-gerar-rel-semana" and n_sem:
        if not sem_ini or not sem_fim:
            return dash.no_update, dash.no_update, html.Span("Selecione a data inicial e final.", style={"color": COR_VERMELHO, "fontWeight": "600"})

        d_ini = str(sem_ini)[:10]
        d_fim = str(sem_fim)[:10]
        if d_fim < d_ini:
            d_ini, d_fim = d_fim, d_ini

        df_s = listar_abastecimentos_usuario(data_ini=d_ini, data_fim=d_fim, quem=quem_sem)
        if df_s.empty:
            msg = html.Span(
                f"Nenhum abastecimento encontrado de {_data_iso_para_br(d_ini)} a {_data_iso_para_br(d_fim)}.",
                style={"color": COR_VERMELHO, "fontWeight": "600"},
            )
            return dash.no_update, dash.no_update, msg

        max_data = str(df_s["data_str"].max())
        titulo = f"Relatório Semanal — {_data_iso_para_br(d_ini)} a {_data_iso_para_br(d_fim)}"
        rel_id = registrar_relatorio_gerado(
            titulo=titulo,
            mes_ano="Período",
            data_ref=max_data,
            quem_filtro=quem_sem or "Todos",
            total_pago=float(df_s["valor_pago_total"].sum()),
            total_esperado_anp=float(df_s["valor_esperado_anp"].sum()),
            qtd_registros=len(df_s),
            data_ini=d_ini,
            data_fim=d_fim,
            tipo_relatorio="semanal",
        )
        return f"?aba=relatorios&rel_id={rel_id}&data={max_data}", dash.no_update, ""

    return dash.no_update, dash.no_update, dash.no_update


@dash.callback(
    Output("url-principal", "search", allow_duplicate=True),
    Input("btn-abrir-rel-dia-cal", "n_clicks"),
    State("store-dia-calendario-sel", "data"),
    State("cal-drop-quem", "value"),
    prevent_initial_call=True,
)
def abrir_relatorio_dia_pelo_calendario(n_clicks, dia_sel, quem):
    if not n_clicks or not dia_sel:
        return dash.no_update
    d_iso = str(dia_sel)[:10]
    df_d = listar_abastecimentos_usuario(data_str=d_iso, quem=quem)
    if df_d.empty:
        return dash.no_update

    dia_br = _data_iso_para_br(d_iso)
    rel_id = registrar_relatorio_gerado(
        titulo=f"Relatório Diário — {dia_br}",
        mes_ano="Diário",
        data_ref=d_iso,
        quem_filtro=quem or "Todos",
        total_pago=float(df_d["valor_pago_total"].sum()),
        total_esperado_anp=float(df_d["valor_esperado_anp"].sum()),
        qtd_registros=len(df_d),
        tipo_relatorio="diario",
    )
    return f"?aba=relatorios&rel_id={rel_id}&data={d_iso}"


@dash.callback(
    Output("lista-ultimos-relatorios-container", "children"),
    Input("store-analises-refresh", "data"),
    Input("store-confirmar-excluir-rel", "data"),
)
def atualizar_lista_ultimos_relatorios(_refresh, pendente_excluir_id):
    df_rels = listar_relatorios_gerados(limite=15)
    if df_rels.empty:
        return html.Div(
            "Nenhum relatório gerado ainda. Gere um relatório diário, semanal ou mensal.",
            style={"fontSize": "12.5px", "color": "#64748B", "padding": "8px 0"},
        )

    itens = []
    for _, r in df_rels.iterrows():
        rel_id = int(r["id"])
        tipo = str(r.get("tipo_relatorio") or "mensal")
        d_ref = str(r.get("data_ref") or "")
        d_ini = str(r.get("data_ini") or "")
        d_fim = str(r.get("data_fim") or "")
        mes_ano = str(r.get("mes_ano") or "")
        titulo_salvo = str(r.get("titulo") or "")

        if tipo == "diario" and d_ref:
            titulo_exibir = f"Relatório Diário — {_data_iso_para_br(d_ref)}"
        elif tipo == "semanal" and d_ini and d_fim:
            titulo_exibir = f"Relatório Semanal — {_data_iso_para_br(d_ini)} a {_data_iso_para_br(d_fim)}"
        elif tipo == "mensal" and mes_ano:
            sufixo_dia = f" (Dia ref. {_data_iso_para_br(d_ref)})" if d_ref else ""
            titulo_exibir = f"Relatório Mensal — {mes_ano}{sufixo_dia}"
        else:
            titulo_exibir = titulo_salvo

        data_link = d_ref or d_fim or date.today().isoformat()
        em_confirmacao = (pendente_excluir_id is not None and int(pendente_excluir_id) == rel_id)

        acoes = [
            dcc.Link(
                "Abrir",
                href=f"/analises?aba=relatorios&rel_id={rel_id}&data={data_link}",
                style={
                    "padding": "5px 9px",
                    "backgroundColor": COR_AZUL,
                    "color": "#FFFFFF",
                    "borderRadius": "6px",
                    "textDecoration": "none",
                    "fontWeight": "700",
                    "fontSize": "11.5px",
                },
            ),
            html.Button(
                "Baixar",
                id={"type": "btn-baixar-relatorio-lista", "index": rel_id},
                n_clicks=0,
                style={
                    "padding": "5px 9px",
                    "backgroundColor": "#FFFFFF",
                    "color": COR_AZUL,
                    "border": f"1px solid {COR_AZUL}",
                    "borderRadius": "6px",
                    "fontWeight": "700",
                    "fontSize": "11.5px",
                    "cursor": "pointer",
                },
            ),
            html.Button(
                "Excluir",
                id={"type": "btn-solicitar-excluir-relatorio", "index": rel_id},
                n_clicks=0,
                style={
                    "padding": "5px 8px",
                    "backgroundColor": "#FEE2E2",
                    "color": "#991B1B",
                    "border": "1px solid #FCA5A5",
                    "borderRadius": "6px",
                    "fontWeight": "700",
                    "fontSize": "11.5px",
                    "cursor": "pointer",
                },
            ),
        ]

        confirmacao_box = html.Div()
        if em_confirmacao:
            confirmacao_box = html.Div(
                style={
                    "marginTop": "8px",
                    "padding": "8px 10px",
                    "borderRadius": "7px",
                    "backgroundColor": "#FEF2F2",
                    "border": "1px solid #FCA5A5",
                    "display": "flex",
                    "justifyContent": "space-between",
                    "alignItems": "center",
                    "gap": "8px",
                    "flexWrap": "wrap",
                },
                children=[
                    html.Span(
                        "Deseja realmente excluir este relatório?",
                        style={"fontSize": "12px", "fontWeight": "700", "color": "#991B1B"},
                    ),
                    html.Div(
                        style={"display": "flex", "gap": "6px"},
                        children=[
                            html.Button(
                                "Sim, excluir",
                                id={"type": "btn-confirmar-excluir-relatorio", "index": rel_id},
                                n_clicks=0,
                                style={
                                    "padding": "4px 10px",
                                    "backgroundColor": "#DC2626",
                                    "color": "#FFFFFF",
                                    "border": "none",
                                    "borderRadius": "6px",
                                    "fontWeight": "700",
                                    "fontSize": "11.5px",
                                    "cursor": "pointer",
                                },
                            ),
                            html.Button(
                                "Cancelar",
                                id={"type": "btn-cancelar-excluir-relatorio", "index": rel_id},
                                n_clicks=0,
                                style={
                                    "padding": "4px 10px",
                                    "backgroundColor": "#FFFFFF",
                                    "color": "#334155",
                                    "border": "1px solid #CBD5E1",
                                    "borderRadius": "6px",
                                    "fontWeight": "700",
                                    "fontSize": "11.5px",
                                    "cursor": "pointer",
                                },
                            ),
                        ],
                    ),
                ],
            )

        itens.append(
            html.Div(
                style={
                    "padding": "9px 10px",
                    "borderBottom": "1px solid #E2E8F0",
                },
                children=[
                    html.Div(
                        style={
                            "display": "flex",
                            "justifyContent": "space-between",
                            "alignItems": "center",
                            "gap": "8px",
                        },
                        children=[
                            html.Div(
                                children=[
                                    html.Div(
                                        titulo_exibir,
                                        style={"fontWeight": "700", "fontSize": "13px", "color": "#0F172A"},
                                    ),
                                    html.Div(
                                        f"{_fmt_rs(r['total_pago'])} | {int(r['qtd_registros'])} reg. | Resp.: {r['quem_filtro']}",
                                        style={"fontSize": "11.5px", "color": "#64748B"},
                                    ),
                                ]
                            ),
                            html.Div(
                                style={"display": "flex", "gap": "6px", "flexShrink": "0", "flexWrap": "wrap"},
                                children=acoes,
                            ),
                        ],
                    ),
                    confirmacao_box,
                ],
            )
        )

    return html.Div(style={"maxHeight": "340px", "overflowY": "auto"}, children=itens)


@dash.callback(
    Output("store-confirmar-excluir-rel", "data"),
    Input({"type": "btn-solicitar-excluir-relatorio", "index": ALL}, "n_clicks"),
    Input({"type": "btn-cancelar-excluir-relatorio", "index": ALL}, "n_clicks"),
    prevent_initial_call=True,
)
def alternar_confirmacao_excluir_relatorio(n_solicitar, n_cancelar):
    if not any(n_solicitar or []) and not any(n_cancelar or []):
        return dash.no_update
    triggered = ctx.triggered_id
    if not isinstance(triggered, dict) or "type" not in triggered:
        return dash.no_update
    if triggered["type"] == "btn-solicitar-excluir-relatorio":
        return int(triggered["index"])
    if triggered["type"] == "btn-cancelar-excluir-relatorio":
        return None
    return dash.no_update


@dash.callback(
    Output("store-analises-refresh", "data", allow_duplicate=True),
    Output("store-confirmar-excluir-rel", "data", allow_duplicate=True),
    Input({"type": "btn-confirmar-excluir-relatorio", "index": ALL}, "n_clicks"),
    State("store-analises-refresh", "data"),
    prevent_initial_call=True,
)
def confirmar_excluir_relatorio_callback(n_clicks_list, refresh_atual):
    if not any(n_clicks_list or []):
        return dash.no_update, dash.no_update
    triggered = ctx.triggered_id
    if isinstance(triggered, dict) and "index" in triggered:
        excluir_relatorio_gerado(int(triggered["index"]))
        return int(refresh_atual or 0) + 1, None
    return dash.no_update, dash.no_update


@dash.callback(
    Output("download-pdf-lista-rel", "data"),
    Input({"type": "btn-baixar-relatorio-lista", "index": ALL}, "n_clicks"),
    prevent_initial_call=True,
)
def baixar_pdf_item_lista_relatorios(n_clicks_list):
    if not any(n_clicks_list or []):
        return dash.no_update
    triggered = ctx.triggered_id
    if not isinstance(triggered, dict) or "index" not in triggered:
        return dash.no_update

    rel_id = int(triggered["index"])
    rel_info = obter_relatorio_por_id(rel_id)
    if not rel_info:
        return dash.no_update

    tipo = str(rel_info.get("tipo_relatorio") or "mensal")
    quem = str(rel_info.get("quem_filtro") or "Todos")
    mes_ano = str(rel_info.get("mes_ano") or "")
    d_ini = str(rel_info.get("data_ini") or "")
    d_fim = str(rel_info.get("data_fim") or "")
    d_ref = str(rel_info.get("data_ref") or d_fim or date.today().isoformat())[:10]
    dia_ref_br = _data_iso_para_br(d_ref)

    if tipo == "diario":
        df_reg = listar_abastecimentos_usuario(data_str=d_ref, quem=quem)
        titulo = f"Relatório Diário — {dia_ref_br}"
        periodo_lbl = f"Dia {dia_ref_br}"
    elif tipo == "semanal" and d_ini and d_fim:
        df_reg = listar_abastecimentos_usuario(data_ini=d_ini, data_fim=d_fim, quem=quem)
        periodo_lbl = f"{_data_iso_para_br(d_ini)} a {_data_iso_para_br(d_fim)}"
        titulo = f"Relatório Semanal — {periodo_lbl}"
    else:
        if not mes_ano or mes_ano in ("Diário", "Período", "Todos"):
            dt_r = datetime.strptime(d_ref, "%Y-%m-%d").date()
            mes_ano = f"{MESES_PT[dt_r.month]}/{dt_r.year}"
        df_reg = listar_abastecimentos_usuario(mes_ano=mes_ano, quem=quem)
        periodo_lbl = mes_ano
        titulo = f"Relatório Mensal — {mes_ano} (Dia ref. {dia_ref_br})"

    pdf_bytes = gerar_pdf_relatorio_bytes(
        titulo=titulo,
        periodo_label=periodo_lbl,
        quem_filtro=quem,
        data_ref_br=dia_ref_br,
        df_registros=df_reg,
    )
    return dcc.send_bytes(pdf_bytes, f"relatorio_{tipo}_{d_ref}.pdf")


# ==============================================================================
# CALLBACKS DA ABA INSERIR DADOS
# ==============================================================================
@dash.callback(
    Output("feedback-inserir-abastecimento", "children", allow_duplicate=True),
    Output("store-analises-refresh", "data", allow_duplicate=True),
    Output("input-litros-abastecimento", "value"),
    Output("input-valor-abastecimento", "value"),
    Input("btn-salvar-abastecimento", "n_clicks"),
    State("input-data-abastecimento", "date"),
    State("drop-municipio-abastecimento", "value"),
    State("input-municipio-novo", "value"),
    State("input-uf-novo", "value"),
    State("drop-produto-abastecimento", "value"),
    State("input-litros-abastecimento", "value"),
    State("input-valor-abastecimento", "value"),
    State("input-quem-abastecimento", "value"),
    State("store-analises-refresh", "data"),
    prevent_initial_call=True,
)
def salvar_novo_abastecimento(
    n_clicks, data_iso, mun_sel, mun_novo, uf_novo, produto, litros, valor_pago, quem, refresh_atual
):
    if not n_clicks:
        return dash.no_update, dash.no_update, dash.no_update, dash.no_update

    if not data_iso or not litros or not valor_pago or float(litros) <= 0 or float(valor_pago) <= 0:
        return (
            html.Span("Preencha corretamente Data, Litros e Valor Pago.", style={"color": COR_VERMELHO, "fontWeight": "700"}),
            dash.no_update,
            dash.no_update,
            dash.no_update,
        )

    mun_final = (mun_novo or "").strip() or (mun_sel or "").strip() or "João Pessoa"
    eh_novo = bool((mun_novo or "").strip())

    res = inserir_abastecimento_usuario(
        data_str=str(data_iso)[:10],
        municipio=mun_final,
        produto_curto=produto or "Gasolina",
        litros=float(litros),
        valor_pago_total=float(valor_pago),
        quem_abasteceu=quem or "Pessoal",
        municipio_novo=eh_novo,
        uf_novo=uf_novo or "",
    )

    msg = html.Div(
        style={
            "padding": "8px 10px",
            "borderRadius": "8px",
            "backgroundColor": "#ECFDF5",
            "border": f"1px solid {COR_VERDE}",
            "color": "#065F46",
            "fontWeight": "600",
        },
        children=f"Abastecimento salvo em {_data_iso_para_br(res['data_str'])}! Referência ANP estimada: {_fmt_rs(res['valor_esperado_anp'])}.",
    )
    return msg, int(refresh_atual or 0) + 1, None, None


@dash.callback(
    Output("url-principal", "search", allow_duplicate=True),
    Output("feedback-inserir-abastecimento", "children", allow_duplicate=True),
    Input("btn-ir-relatorio-inserir", "n_clicks"),
    State("input-data-abastecimento", "date"),
    State("input-quem-abastecimento", "value"),
    prevent_initial_call=True,
)
def ir_para_relatorio_do_dia_inserir(n_clicks, data_iso, quem_input):
    if not n_clicks:
        return dash.no_update, dash.no_update

    d_iso = str(data_iso or date.today().isoformat())[:10]
    df_dia = listar_abastecimentos_usuario(data_str=d_iso)
    if df_dia.empty:
        aviso = html.Span(
            f"Nenhum abastecimento salvo no dia {_data_iso_para_br(d_iso)}. Salve ao menos um registro antes de abrir o relatório.",
            style={"color": COR_VERMELHO, "fontWeight": "700"},
        )
        return dash.no_update, aviso

    quem_clean = (quem_input or "").strip()
    df_quem = df_dia[df_dia["quem_abasteceu"] == quem_clean] if quem_clean else pd.DataFrame()
    if not df_quem.empty:
        df_usar = df_quem
        quem_filtro = quem_clean
    else:
        df_usar = df_dia
        quem_filtro = "Todos"

    dia_br = _data_iso_para_br(d_iso)
    rel_id = registrar_relatorio_gerado(
        titulo=f"Relatório Diário — {dia_br}",
        mes_ano="Diário",
        data_ref=d_iso,
        quem_filtro=quem_filtro,
        total_pago=float(df_usar["valor_pago_total"].sum()),
        total_esperado_anp=float(df_usar["valor_esperado_anp"].sum()),
        qtd_registros=len(df_usar),
        tipo_relatorio="diario",
    )
    return f"?aba=relatorios&rel_id={rel_id}&data={d_iso}", ""


@dash.callback(
    Output("download-pdf-inserir", "data"),
    Output("feedback-inserir-abastecimento", "children", allow_duplicate=True),
    Input("btn-baixar-pdf-inserir", "n_clicks"),
    State("input-data-abastecimento", "date"),
    State("input-quem-abastecimento", "value"),
    prevent_initial_call=True,
)
def baixar_pdf_direto_inserir(n_clicks, data_iso, quem_input):
    if not n_clicks:
        return dash.no_update, dash.no_update

    d_iso = str(data_iso or date.today().isoformat())[:10]
    df_dia = listar_abastecimentos_usuario(data_str=d_iso)
    if df_dia.empty:
        aviso = html.Span(
            f"Nenhum abastecimento encontrado no dia {_data_iso_para_br(d_iso)} para gerar PDF.",
            style={"color": COR_VERMELHO, "fontWeight": "700"},
        )
        return dash.no_update, aviso

    quem_clean = (quem_input or "").strip()
    df_quem = df_dia[df_dia["quem_abasteceu"] == quem_clean] if quem_clean else pd.DataFrame()
    df_usar = df_quem if not df_quem.empty else df_dia
    quem_filtro = quem_clean if not df_quem.empty else "Todos"

    dia_br = _data_iso_para_br(d_iso)
    pdf_bytes = gerar_pdf_relatorio_bytes(
        titulo=f"Relatório Diário — {dia_br}",
        periodo_label=f"Dia {dia_br}",
        quem_filtro=quem_filtro,
        data_ref_br=dia_br,
        df_registros=df_usar,
    )
    nome_arquivo = f"relatorio_diario_{d_iso}.pdf"
    return dcc.send_bytes(pdf_bytes, nome_arquivo), ""


@dash.callback(
    Output("tabela-abastecimentos-inserir", "children"),
    Input("store-analises-refresh", "data"),
    Input("chk-filtrar-apenas-dia-inserir", "value"),
    Input("input-data-abastecimento", "date"),
)
def atualizar_tabela_inserir(_refresh, apenas_dia, data_iso):
    filtrar_dia = "SIM" in (apenas_dia or [])
    df = listar_abastecimentos_usuario(data_str=str(data_iso)[:10] if (filtrar_dia and data_iso) else None)

    if df.empty:
        return html.Div(
            "Nenhum abastecimento encontrado para o filtro atual.",
            style={"fontSize": "13px", "color": "#64748B", "padding": "12px 0"},
        )

    linhas = []
    for _, r in df.head(60).iterrows():
        reg_id = int(r["id"])
        linhas.append(
            html.Tr(
                [
                    html.Td(r["data_br"]),
                    html.Td(r["municipio_fmt"]),
                    html.Td(r["produto_curto"]),
                    html.Td(f"{_fmt_num(r['litros'], 2)} L", className="num"),
                    html.Td(_fmt_rs(r["valor_pago_total"]), className="num"),
                    html.Td(_fmt_rs(r["valor_esperado_anp"]), className="num"),
                    html.Td(r["quem_abasteceu"]),
                    html.Td(
                        html.Button(
                            "Excluir",
                            id={"type": "btn-excluir-abastecimento", "index": reg_id},
                            n_clicks=0,
                            style={
                                "padding": "3px 8px",
                                "backgroundColor": "#FEE2E2",
                                "color": "#991B1B",
                                "border": "1px solid #FCA5A5",
                                "borderRadius": "5px",
                                "fontSize": "11.5px",
                                "fontWeight": "700",
                                "cursor": "pointer",
                            },
                        ),
                        className="num",
                    ),
                ]
            )
        )

    return html.Div(
        className="styled-table-wrapper",
        style={"maxHeight": "430px"},
        children=[
            html.Table(
                className="styled-table",
                children=[
                    html.Thead(
                        html.Tr(
                            [
                                html.Th("Data"),
                                html.Th("Município"),
                                html.Th("Combustível"),
                                html.Th("Litros", className="num"),
                                html.Th("Pago", className="num"),
                                html.Th("Ref. ANP", className="num"),
                                html.Th("Resp."),
                                html.Th("Ação", className="num"),
                            ]
                        )
                    ),
                    html.Tbody(linhas),
                ],
            )
        ],
    )


@dash.callback(
    Output("store-analises-refresh", "data", allow_duplicate=True),
    Input({"type": "btn-excluir-abastecimento", "index": ALL}, "n_clicks"),
    State("store-analises-refresh", "data"),
    prevent_initial_call=True,
)
def excluir_registro_abastecimento(n_clicks_list, refresh_atual):
    if not any(n_clicks_list or []):
        return dash.no_update
    triggered = ctx.triggered_id
    if isinstance(triggered, dict) and "index" in triggered:
        excluir_abastecimento_usuario(int(triggered["index"]))
        return int(refresh_atual or 0) + 1
    return dash.no_update


# ==============================================================================
# CALLBACKS DA ABA RELATÓRIOS (KPIs, COMPARATIVO MENSAL/SEMANAL E PDF)
# ==============================================================================
def _obter_df_relatorio_atual(ctx_rel: dict, dia_ref: str, quem: str, comb: str) -> tuple[pd.DataFrame, str, str]:
    tipo = str(ctx_rel.get("tipo") or "mensal")
    mes_ano = str(ctx_rel.get("mes_ano") or "")
    d_ini = str(ctx_rel.get("data_ini") or "")
    d_fim = str(ctx_rel.get("data_fim") or "")
    combs = None if (not comb or comb == "Todos") else [comb]

    if tipo == "diario":
        d_iso = str(dia_ref or date.today().isoformat())[:10]
        df = listar_abastecimentos_usuario(data_str=d_iso, quem=quem, combustiveis=combs)
        dia_br = _data_iso_para_br(d_iso)
        return df, f"Relatório Diário — {dia_br}", f"Dia {dia_br}"

    if tipo == "semanal" and d_ini and d_fim:
        df = listar_abastecimentos_usuario(data_ini=d_ini, data_fim=d_fim, quem=quem, combustiveis=combs)
        lbl = f"{_data_iso_para_br(d_ini)} a {_data_iso_para_br(d_fim)}"
        return df, f"Relatório Semanal — {lbl}", f"Semana ({lbl})"

    if not mes_ano or mes_ano in ("Diário", "Período", "Todos"):
        dt_r = datetime.strptime(str(dia_ref)[:10], "%Y-%m-%d").date()
        mes_ano = f"{MESES_PT[dt_r.month]}/{dt_r.year}"
    df = listar_abastecimentos_usuario(mes_ano=mes_ano, quem=quem, combustiveis=combs)
    dia_br = _data_iso_para_br(dia_ref)
    return df, f"Relatório Mensal — {mes_ano} (Dia ref. {dia_br})", mes_ano


def _construir_kpi_card(titulo: str, valor: str, sub: str, classe_cor: str = "kpi-card-skyblue") -> html.Div:
    return html.Div(
        className=f"kpi-card {classe_cor}",
        children=[
            html.Div(
                children=[
                    html.Div(titulo, className="kpi-title"),
                    html.Div(valor, className="kpi-value", style={"fontSize": "22px"}),
                    html.Div(sub, className="kpi-sub"),
                ]
            )
        ],
    )


@dash.callback(
    Output("rel-titulo-cabecalho", "children"),
    Output("rel-subtitulo-cabecalho", "children"),
    Output("rel-kpis-atuais-container", "children"),
    Output("rel-comparativo-conteudo", "children"),
    Output("rel-detalhamento-atual-container", "children"),
    Input("store-contexto-relatorio", "data"),
    Input("rel-dia-referencia", "date"),
    Input("rel-filtro-quem", "value"),
    Input("rel-filtro-comb", "value"),
    Input("rel-comp-mes-ano", "value"),
    Input("rel-comp-semana-range", "start_date"),
    Input("rel-comp-semana-range", "end_date"),
)
def atualizar_painel_relatorio(
    ctx_rel, dia_ref, quem, comb, comp_mes_ano, comp_sem_ini, comp_sem_fim
):
    ctx_rel = ctx_rel or {}
    tipo = str(ctx_rel.get("tipo") or "mensal")
    dia_ref_iso = str(dia_ref or date.today().isoformat())[:10]
    dia_ref_br = _data_iso_para_br(dia_ref_iso)
    combs = None if (not comb or comb == "Todos") else [comb]

    df_atual, titulo_dinamico, periodo_atual_lbl = _obter_df_relatorio_atual(
        ctx_rel, dia_ref_iso, quem, comb
    )
    subtitulo = f"Recorte: {periodo_atual_lbl} | Dia de Referência: {dia_ref_br} | Responsável: {quem or 'Todos'}"

    total_pago = float(df_atual["valor_pago_total"].sum()) if not df_atual.empty else 0.0
    total_anp = float(df_atual["valor_esperado_anp"].sum()) if not df_atual.empty else 0.0
    total_litros = float(df_atual["litros"].sum()) if not df_atual.empty else 0.0
    pm_atual = (total_pago / total_litros) if total_litros > 0 else 0.0
    diff_anp = total_pago - total_anp
    pct_anp = (diff_anp / total_anp * 100.0) if total_anp > 0 else 0.0

    df_dia_especifico = listar_abastecimentos_usuario(data_str=dia_ref_iso, quem=quem, combustiveis=combs)
    gasto_dia_ref = float(df_dia_especifico["valor_pago_total"].sum()) if not df_dia_especifico.empty else 0.0
    litros_dia_ref = float(df_dia_especifico["litros"].sum()) if not df_dia_especifico.empty else 0.0

    kpis_atuais = html.Div(
        style={"display": "grid", "gridTemplateColumns": "repeat(4, 1fr)", "gap": "14px"},
        children=[
            _construir_kpi_card(
                "Total Pago no Período",
                _fmt_rs(total_pago),
                f"{len(df_atual)} abastecimento(s) no recorte",
                "kpi-card-skyblue",
            ),
            _construir_kpi_card(
                "Referência ANP (Estimada)",
                _fmt_rs(total_anp),
                f"Diferença: {_fmt_rs(diff_anp)} ({_fmt_pct(pct_anp)})",
                "kpi-card-green" if diff_anp <= 0 else "kpi-card-orange",
            ),
            _construir_kpi_card(
                "Volume e Preço Médio",
                f"{_fmt_num(total_litros, 1)} L",
                f"Preço médio pago: {_fmt_rs(pm_atual)}/L",
                "kpi-card-skyblue",
            ),
            _construir_kpi_card(
                "Dia de Referência",
                _fmt_rs(gasto_dia_ref),
                f"Data: {dia_ref_br} | Volume: {_fmt_num(litros_dia_ref, 1)} L",
                "kpi-card-amber",
            ),
        ],
    )

    comparativo_ui = html.Div()
    if tipo in ("mensal", "semanal"):
        if tipo == "mensal":
            comp_label = comp_mes_ano or mes_ano_anterior(periodo_atual_lbl) or periodo_atual_lbl
            df_comp = listar_abastecimentos_usuario(mes_ano=comp_label, quem=quem, combustiveis=combs)
        else:
            c_ini = str(comp_sem_ini or "")[:10]
            c_fim = str(comp_sem_fim or "")[:10]
            if c_ini and c_fim and c_fim < c_ini:
                c_ini, c_fim = c_fim, c_ini
            df_comp = (
                listar_abastecimentos_usuario(data_ini=c_ini, data_fim=c_fim, quem=quem, combustiveis=combs)
                if (c_ini and c_fim)
                else pd.DataFrame()
            )
            comp_label = f"{_data_iso_para_br(c_ini)} a {_data_iso_para_br(c_fim)}" if (c_ini and c_fim) else "Período anterior"

        comp_pago = float(df_comp["valor_pago_total"].sum()) if not df_comp.empty else 0.0
        comp_litros = float(df_comp["litros"].sum()) if not df_comp.empty else 0.0
        comp_pm = (comp_pago / comp_litros) if comp_litros > 0 else 0.0

        delta_pago = total_pago - comp_pago
        pct_pago = (delta_pago / comp_pago * 100.0) if comp_pago > 0 else (100.0 if total_pago > 0 else 0.0)

        delta_litros = total_litros - comp_litros
        pct_litros = (delta_litros / comp_litros * 100.0) if comp_litros > 0 else (100.0 if total_litros > 0 else 0.0)

        delta_pm = pm_atual - comp_pm
        pct_pm = (delta_pm / comp_pm * 100.0) if comp_pm > 0 else (100.0 if pm_atual > 0 else 0.0)

        grp_a = (
            df_atual.groupby("produto_curto", as_index=False).agg(
                pago_atual=("valor_pago_total", "sum"),
                litros_atual=("litros", "sum"),
            )
            if not df_atual.empty
            else pd.DataFrame(columns=["produto_curto", "pago_atual", "litros_atual"])
        )
        grp_c = (
            df_comp.groupby("produto_curto", as_index=False).agg(
                pago_comp=("valor_pago_total", "sum"),
                litros_comp=("litros", "sum"),
            )
            if not df_comp.empty
            else pd.DataFrame(columns=["produto_curto", "pago_comp", "litros_comp"])
        )

        df_comp_comb = pd.merge(grp_a, grp_c, on="produto_curto", how="outer").fillna(0.0)
        if not df_comp_comb.empty:
            df_comp_comb["pm_atual"] = df_comp_comb.apply(
                lambda r: (r["pago_atual"] / r["litros_atual"]) if r["litros_atual"] > 0 else 0.0, axis=1
            )
            df_comp_comb["pm_comp"] = df_comp_comb.apply(
                lambda r: (r["pago_comp"] / r["litros_comp"]) if r["litros_comp"] > 0 else 0.0, axis=1
            )
            df_comp_comb["dif_pago"] = df_comp_comb["pago_atual"] - df_comp_comb["pago_comp"]
            df_comp_comb["var_pct"] = df_comp_comb.apply(
                lambda r: ((r["dif_pago"] / r["pago_comp"]) * 100.0)
                if r["pago_comp"] > 0
                else (100.0 if r["pago_atual"] > 0 else 0.0),
                axis=1,
            )
            df_comp_comb = df_comp_comb.sort_values("pago_atual", ascending=False).reset_index(drop=True)
            idx_maior = df_comp_comb["dif_pago"].abs().idxmax()
            comb_destaque = str(df_comp_comb.loc[idx_maior, "produto_curto"])
            dif_destaque = float(df_comp_comb.loc[idx_maior, "dif_pago"])
        else:
            comb_destaque = "Sem dados"
            dif_destaque = 0.0

        cards_comp = html.Div(
            style={"display": "grid", "gridTemplateColumns": "repeat(4, 1fr)", "gap": "14px", "marginBottom": "16px"},
            children=[
                _construir_kpi_card(
                    "Diferença de Gasto Total",
                    f"{'+' if delta_pago > 0 else ''}{_fmt_rs(delta_pago)}",
                    f"Atual: {_fmt_rs(total_pago)} vs. Comp.: {_fmt_rs(comp_pago)} ({_fmt_pct(pct_pago)})",
                    "kpi-card-orange" if delta_pago > 0 else "kpi-card-green",
                ),
                _construir_kpi_card(
                    "Diferença no Preço Médio/L",
                    f"{'+' if delta_pm > 0 else ''}{_fmt_rs(delta_pm)}/L",
                    f"Atual: {_fmt_rs(pm_atual)}/L vs. Comp.: {_fmt_rs(comp_pm)}/L ({_fmt_pct(pct_pm)})",
                    "kpi-card-orange" if delta_pm > 0 else "kpi-card-green",
                ),
                _construir_kpi_card(
                    "Diferença de Volume (L)",
                    f"{'+' if delta_litros > 0 else ''}{_fmt_num(delta_litros, 1)} L",
                    f"Atual: {_fmt_num(total_litros, 1)} L vs. Comp.: {_fmt_num(comp_litros, 1)} L ({_fmt_pct(pct_litros)})",
                    "kpi-card-skyblue",
                ),
                _construir_kpi_card(
                    "Maior Variação por Combustível",
                    comb_destaque,
                    f"Impacto: {'+' if dif_destaque > 0 else ''}{_fmt_rs(dif_destaque)}",
                    "kpi-card-amber",
                ),
            ],
        )

        fig_barras = go.Figure()
        if not df_comp_comb.empty:
            fig_barras.add_trace(
                go.Bar(
                    name=f"Atual ({periodo_atual_lbl})",
                    x=df_comp_comb["produto_curto"],
                    y=df_comp_comb["pago_atual"],
                    marker_color=COR_AZUL,
                    text=[_fmt_rs(v) for v in df_comp_comb["pago_atual"]],
                    textposition="outside",
                )
            )
            fig_barras.add_trace(
                go.Bar(
                    name=f"Comparado ({comp_label})",
                    x=df_comp_comb["produto_curto"],
                    y=df_comp_comb["pago_comp"],
                    marker_color=COR_LARANJA,
                    text=[_fmt_rs(v) for v in df_comp_comb["pago_comp"]],
                    textposition="outside",
                )
            )
        fig_barras.update_layout(
            barmode="group",
            height=300,
            margin=dict(l=20, r=20, t=28, b=35),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="#F8FAFC",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            yaxis=dict(title="Gasto (R$)", gridcolor="#E2E8F0"),
            xaxis=dict(title=""),
        )

        fig_evolucao = go.Figure()
        if not df_atual.empty:
            df_a_ord = df_atual.copy()
            if tipo == "mensal":
                df_a_ord["eixo"] = df_a_ord["dia"].astype(int)
                eixo_titulo = "Dia do Mês"
            else:
                d0_a = datetime.strptime(str(ctx_rel.get("data_ini") or df_a_ord["data_str"].min())[:10], "%Y-%m-%d").date()
                df_a_ord["eixo"] = df_a_ord["data_str"].map(
                    lambda s: (datetime.strptime(str(s)[:10], "%Y-%m-%d").date() - d0_a).days + 1
                )
                eixo_titulo = "Dia da Semana (1º ao 7º dia)"
            ev_a = df_a_ord.groupby("eixo", as_index=False)["valor_pago_total"].sum().sort_values("eixo")
            fig_evolucao.add_trace(
                go.Scatter(
                    name=f"Atual ({periodo_atual_lbl})",
                    x=ev_a["eixo"],
                    y=ev_a["valor_pago_total"],
                    mode="lines+markers",
                    line=dict(color=COR_AZUL, width=3),
                    marker=dict(size=7),
                )
            )
        else:
            eixo_titulo = "Dia do Período"

        if not df_comp.empty:
            df_c_ord = df_comp.copy()
            if tipo == "mensal":
                df_c_ord["eixo"] = df_c_ord["dia"].astype(int)
            else:
                d0_c = datetime.strptime(str(comp_sem_ini or df_c_ord["data_str"].min())[:10], "%Y-%m-%d").date()
                df_c_ord["eixo"] = df_c_ord["data_str"].map(
                    lambda s: (datetime.strptime(str(s)[:10], "%Y-%m-%d").date() - d0_c).days + 1
                )
            ev_c = df_c_ord.groupby("eixo", as_index=False)["valor_pago_total"].sum().sort_values("eixo")
            fig_evolucao.add_trace(
                go.Scatter(
                    name=f"Comparado ({comp_label})",
                    x=ev_c["eixo"],
                    y=ev_c["valor_pago_total"],
                    mode="lines+markers",
                    line=dict(color=COR_LARANJA, width=2.5, dash="dash"),
                    marker=dict(size=6),
                )
            )

        fig_evolucao.update_layout(
            height=300,
            margin=dict(l=20, r=20, t=28, b=35),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="#F8FAFC",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            yaxis=dict(title="Gasto Diário (R$)", gridcolor="#E2E8F0"),
            xaxis=dict(title=eixo_titulo, dtick=1 if tipo == "semanal" else None, gridcolor="#E2E8F0"),
        )

        linhas_comp = []
        for _, r in df_comp_comb.iterrows():
            dif_v = float(r["dif_pago"])
            tag_status = "AUMENTO" if dif_v > 0.01 else ("REDUÇÃO" if dif_v < -0.01 else "ESTÁVEL")
            cor_tag = "#991B1B" if dif_v > 0.01 else ("#065F46" if dif_v < -0.01 else "#334155")
            bg_tag = "#FEE2E2" if dif_v > 0.01 else ("#DCFCE7" if dif_v < -0.01 else "#F1F5F9")
            linhas_comp.append(
                html.Tr(
                    [
                        html.Td(r["produto_curto"], style={"fontWeight": "700"}),
                        html.Td(_fmt_rs(r["pago_atual"]), className="num"),
                        html.Td(_fmt_rs(r["pago_comp"]), className="num"),
                        html.Td(f"{'+' if dif_v > 0 else ''}{_fmt_rs(dif_v)}", className="num", style={"fontWeight": "700"}),
                        html.Td(
                            html.Span(
                                f"{tag_status} ({_fmt_pct(r['var_pct'])})",
                                style={
                                    "padding": "2px 7px",
                                    "borderRadius": "6px",
                                    "fontSize": "11px",
                                    "fontWeight": "700",
                                    "backgroundColor": bg_tag,
                                    "color": cor_tag,
                                },
                            ),
                            className="num",
                        ),
                        html.Td(f"{_fmt_num(r['litros_atual'], 1)} L", className="num"),
                        html.Td(f"{_fmt_num(r['litros_comp'], 1)} L", className="num"),
                        html.Td(f"{_fmt_rs(r['pm_atual'])}/L" if r["pm_atual"] > 0 else "-", className="num"),
                        html.Td(f"{_fmt_rs(r['pm_comp'])}/L" if r["pm_comp"] > 0 else "-", className="num"),
                    ]
                )
            )

        tabela_comp_card = html.Div(
            className="card",
            style={"marginTop": "16px"},
            children=[
                html.Div("Comparativo Detalhado por Tipo de Combustível", className="card-title"),
                html.Div(
                    f"Confronto direto entre {periodo_atual_lbl} e {comp_label}.",
                    className="card-subtitle",
                ),
                html.Div(
                    className="styled-table-wrapper",
                    children=[
                        html.Table(
                            className="styled-table",
                            children=[
                                html.Thead(
                                    html.Tr(
                                        [
                                            html.Th("Combustível"),
                                            html.Th("Gasto Atual", className="num"),
                                            html.Th("Gasto Comp.", className="num"),
                                            html.Th("Diferença (R$)", className="num"),
                                            html.Th("Status / Var.", className="num"),
                                            html.Th("Litros Atual", className="num"),
                                            html.Th("Litros Comp.", className="num"),
                                            html.Th("PM Atual", className="num"),
                                            html.Th("PM Comp.", className="num"),
                                        ]
                                    )
                                ),
                                html.Tbody(linhas_comp)
                                if linhas_comp
                                else html.Tbody(
                                    html.Tr(html.Td("Sem registros para comparar nestes períodos.", colSpan=9))
                                ),
                            ],
                        )
                    ],
                ),
            ],
        )

        comparativo_ui = html.Div(
            children=[
                cards_comp,
                html.Div(
                    style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px"},
                    children=[
                        html.Div(
                            className="card",
                            children=[
                                html.Div("Gasto por Tipo de Combustível (Atual vs. Comparado)", className="card-title"),
                                dcc.Graph(figure=fig_barras, config={"displayModeBar": False}),
                            ],
                        ),
                        html.Div(
                            className="card",
                            children=[
                                html.Div("Evolução Diária de Gastos (Atual vs. Comparado)", className="card-title"),
                                dcc.Graph(figure=fig_evolucao, config={"displayModeBar": False}),
                            ],
                        ),
                    ],
                ),
                tabela_comp_card,
            ]
        )

    if df_atual.empty:
        detalhamento_ui = html.Div(
            className="card",
            children=[
                html.Div("Nenhum abastecimento encontrado para este relatório.", className="card-title"),
                html.Div("Verifique se os registros foram excluídos ou selecione outra data/período."),
            ],
        )
    else:
        grp_comb_atual = (
            df_atual.groupby("produto_curto", as_index=False)
            .agg(
                pago=("valor_pago_total", "sum"),
                anp=("valor_esperado_anp", "sum"),
                litros=("litros", "sum"),
            )
            .sort_values("pago", ascending=False)
        )
        fig_comb_atual = go.Figure()
        fig_comb_atual.add_trace(
            go.Bar(
                name="Valor Pago (R$)",
                x=grp_comb_atual["produto_curto"],
                y=grp_comb_atual["pago"],
                marker_color=COR_AZUL,
            )
        )
        fig_comb_atual.add_trace(
            go.Bar(
                name="Referência ANP (R$)",
                x=grp_comb_atual["produto_curto"],
                y=grp_comb_atual["anp"],
                marker_color=COR_VERDE,
            )
        )
        fig_comb_atual.update_layout(
            barmode="group",
            height=290,
            margin=dict(l=20, r=20, t=28, b=35),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="#F8FAFC",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            yaxis=dict(title="Valor (R$)", gridcolor="#E2E8F0"),
        )

        linhas_det = [
            html.Tr(
                [
                    html.Td(r["data_br"]),
                    html.Td(r["municipio_fmt"]),
                    html.Td(r["produto_curto"], style={"fontWeight": "600"}),
                    html.Td(f"{_fmt_num(r['litros'], 2)} L", className="num"),
                    html.Td(f"{_fmt_rs(r['preco_pago_litro'])}/L", className="num"),
                    html.Td(_fmt_rs(r["valor_pago_total"]), className="num", style={"fontWeight": "700"}),
                    html.Td(_fmt_rs(r["valor_esperado_anp"]), className="num"),
                    html.Td(r["quem_abasteceu"]),
                ]
            )
            for _, r in df_atual.iterrows()
        ]

        detalhamento_ui = html.Div(
            style={"display": "grid", "gridTemplateColumns": "1fr 1.55fr", "gap": "16px"},
            children=[
                html.Div(
                    className="card",
                    children=[
                        html.Div("Gasto por Combustível (Relatório Atual)", className="card-title"),
                        html.Div("Comparação entre o valor pago e a referência média da ANP.", className="card-subtitle"),
                        dcc.Graph(figure=fig_comb_atual, config={"displayModeBar": False}),
                    ],
                ),
                html.Div(
                    className="card",
                    children=[
                        html.Div("Lançamentos Incluídos neste Relatório", className="card-title"),
                        html.Div(f"Total consolidado: {_fmt_rs(total_pago)}", className="card-subtitle"),
                        html.Div(
                            className="styled-table-wrapper",
                            style={"maxHeight": "290px"},
                            children=[
                                html.Table(
                                    className="styled-table",
                                    children=[
                                        html.Thead(
                                            html.Tr(
                                                [
                                                    html.Th("Data"),
                                                    html.Th("Município"),
                                                    html.Th("Combustível"),
                                                    html.Th("Litros", className="num"),
                                                    html.Th("Preço/L", className="num"),
                                                    html.Th("Pago", className="num"),
                                                    html.Th("Ref. ANP", className="num"),
                                                    html.Th("Resp."),
                                                ]
                                            )
                                        ),
                                        html.Tbody(linhas_det),
                                    ],
                                )
                            ],
                        ),
                    ],
                ),
            ],
        )

    return titulo_dinamico, subtitulo, kpis_atuais, comparativo_ui, detalhamento_ui


@dash.callback(
    Output("download-pdf-relatorio", "data"),
    Input("btn-baixar-pdf-relatorio", "n_clicks"),
    State("store-contexto-relatorio", "data"),
    State("rel-dia-referencia", "date"),
    State("rel-filtro-quem", "value"),
    State("rel-filtro-comb", "value"),
    State("rel-comp-mes-ano", "value"),
    State("rel-comp-semana-range", "start_date"),
    State("rel-comp-semana-range", "end_date"),
    prevent_initial_call=True,
)
def baixar_pdf_aba_relatorios(
    n_clicks, ctx_rel, dia_ref, quem, comb, comp_mes_ano, comp_sem_ini, comp_sem_fim
):
    if not n_clicks:
        return dash.no_update

    ctx_rel = ctx_rel or {}
    tipo = str(ctx_rel.get("tipo") or "mensal")
    dia_ref_iso = str(dia_ref or date.today().isoformat())[:10]
    dia_ref_br = _data_iso_para_br(dia_ref_iso)
    combs = None if (not comb or comb == "Todos") else [comb]

    df_atual, titulo_dinamico, periodo_atual_lbl = _obter_df_relatorio_atual(
        ctx_rel, dia_ref_iso, quem, comb
    )

    df_comp = None
    periodo_comp_lbl = None
    if tipo == "mensal":
        periodo_comp_lbl = comp_mes_ano or mes_ano_anterior(periodo_atual_lbl) or periodo_atual_lbl
        df_comp = listar_abastecimentos_usuario(mes_ano=periodo_comp_lbl, quem=quem, combustiveis=combs)
    elif tipo == "semanal":
        c_ini = str(comp_sem_ini or "")[:10]
        c_fim = str(comp_sem_fim or "")[:10]
        if c_ini and c_fim:
            if c_fim < c_ini:
                c_ini, c_fim = c_fim, c_ini
            periodo_comp_lbl = f"{_data_iso_para_br(c_ini)} a {_data_iso_para_br(c_fim)}"
            df_comp = listar_abastecimentos_usuario(data_ini=c_ini, data_fim=c_fim, quem=quem, combustiveis=combs)

    pdf_bytes = gerar_pdf_relatorio_bytes(
        titulo=titulo_dinamico,
        periodo_label=periodo_atual_lbl,
        quem_filtro=quem or "Todos",
        data_ref_br=dia_ref_br,
        df_registros=df_atual,
        df_comparacao=df_comp,
        periodo_comp_label=periodo_comp_lbl,
    )
    nome_arq = f"relatorio_{tipo}_{dia_ref_iso}.pdf"
    return dcc.send_bytes(pdf_bytes, nome_arq)