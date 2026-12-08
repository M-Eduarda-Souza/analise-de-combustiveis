import os
import urllib.parse
from pathlib import Path
from urllib.parse import parse_qs, urlencode

import dash
from dash import Dash, html, dcc, Input, Output, State

from core.database import inicializar_banco, obter_periodo_cobertura

APP_DIR = Path(__file__).resolve().parent

inicializar_banco()

app = Dash(
    __name__,
    use_pages=True,
    pages_folder=str(APP_DIR / "pages"),
    suppress_callback_exceptions=True,
    title="ANP Preditivo | Apoio à Decisão de Abastecimento",
)

server = app.server


def icone_svg(nome: str, tamanho: int = 19) -> html.Img:
    svgs = {
        "menu": '<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>',
        "grid": '<svg xmlns="http://www.w3.org/2000/svg" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>',
        "doc": '<svg xmlns="http://www.w3.org/2000/svg" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>',
        "trend": '<svg xmlns="http://www.w3.org/2000/svg" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>',
    }

    encoded = urllib.parse.quote(svgs.get(nome, ""))

    return html.Img(
        src=f"data:image/svg+xml;utf8,{encoded}",
        style={
            "width": f"{tamanho}px",
            "height": f"{tamanho}px",
            "flexShrink": "0",
        },
    )


app.index_string = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
    {%metas%}
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{%title%}</title>
    {%favicon%}
    {%css%}
    <style>
        :root {
            --okabe-black: #000000;
            --okabe-orange: #E69F00;
            --okabe-skyblue: #56B4E9;
            --okabe-green: #009E73;
            --okabe-yellow: #F0E442;
            --okabe-blue: #0072B2;
            --okabe-vermillion: #D55E00;
            --okabe-purple: #CC79A7;
            --okabe-grey: #999999;
            --bg-canvas: #F0F3F8;
            --card-bg: #FFFFFF;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
        }

        html,
        body {
            background-color: var(--bg-canvas);
            color: var(--okabe-black);
            font-size: 14px;
            max-width: 100%;
            overflow-x: hidden;
        }

        .app-shell {
            display: flex;
            min-height: 100vh;
            width: 100%;
            max-width: 100vw;
        }

        .sidebar {
            width: 235px;
            min-width: 235px;
            background-color: var(--okabe-blue);
            color: #FFFFFF;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            padding: 22px 0 18px 0;
            box-shadow: 2px 0 10px rgba(0, 0, 0, 0.08);
            transition: width 0.22s ease, min-width 0.22s ease;
        }

        .sidebar.collapsed {
            width: 72px;
            min-width: 72px;
        }

        .sidebar-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 22px 26px 22px;
            font-size: 20px;
            font-weight: 700;
            letter-spacing: 0.5px;
        }

        .sidebar.collapsed .sidebar-header {
            justify-content: center;
            padding: 0 10px 26px 10px;
        }

        .sidebar.collapsed .sidebar-title-text,
        .sidebar.collapsed .nav-label,
        .sidebar.collapsed .sidebar-footer-text,
        .sidebar.collapsed .nav-sub-list {
            display: none !important;
        }

        .toggle-btn {
            background: transparent;
            border: none;
            cursor: pointer;
            padding: 6px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .toggle-btn:hover {
            background-color: rgba(255, 255, 255, 0.16);
        }

        .nav-list {
            display: flex;
            flex-direction: column;
            gap: 8px;
            padding-left: 12px;
        }

        .sidebar.collapsed .nav-list {
            padding-left: 8px;
        }

        .nav-item {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 13px 18px;
            color: #FFFFFF;
            text-decoration: none;
            font-size: 15px;
            font-weight: 500;
            border-radius: 12px 0 0 12px;
            transition: background-color 0.18s ease;
        }

        .nav-btn-toggle {
            width: 100%;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            padding: 13px 18px;
            background: transparent;
            border: none;
            color: #FFFFFF;
            font-size: 15px;
            font-weight: 500;
            border-radius: 12px 0 0 12px;
            cursor: pointer;
            text-align: left;
            transition: background-color 0.18s ease;
        }

        .sidebar.collapsed .nav-item,
        .sidebar.collapsed .nav-btn-toggle {
            justify-content: center;
            padding: 13px 10px;
        }

        .nav-item:hover,
        .nav-btn-toggle:hover {
            background-color: rgba(255, 255, 255, 0.14);
        }

        .nav-btn-toggle.expanded {
            background-color: rgba(255, 255, 255, 0.14);
            font-weight: 600;
        }

        .nav-item.active,
        .nav-btn-toggle.active {
            background-color: var(--bg-canvas);
            color: var(--okabe-black);
            font-weight: 700;
        }

        .nav-triangle {
            font-size: 12px;
            line-height: 1;
            opacity: 0.9;
            flex-shrink: 0;
        }

        .nav-sub-list {
            display: flex;
            flex-direction: column;
            gap: 4px;
            padding-left: 22px;
            margin-top: -2px;
            margin-bottom: 4px;
        }

        .nav-sub-item {
            display: flex;
            align-items: center;
            gap: 9px;
            padding: 8px 14px;
            color: rgba(255, 255, 255, 0.92);
            text-decoration: none;
            font-size: 13.5px;
            font-weight: 500;
            border-radius: 10px 0 0 10px;
            transition: background-color 0.18s ease;
        }

        .nav-sub-item:hover {
            background-color: rgba(255, 255, 255, 0.14);
        }

        .nav-sub-item.active {
            background-color: var(--bg-canvas);
            color: var(--okabe-black);
            font-weight: 700;
        }

        .nav-sub-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background-color: currentColor;
            opacity: 0.75;
            flex-shrink: 0;
        }

        .nav-badge-icon {
            width: 24px;
            height: 24px;
            border-radius: 6px;
            background-color: rgba(255, 255, 255, 0.18);
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 12px;
            font-weight: 800;
            flex-shrink: 0;
        }

        .nav-item.active .nav-badge-icon,
        .nav-btn-toggle.active .nav-badge-icon {
            background-color: var(--okabe-blue);
            color: #FFFFFF;
        }

        .sidebar-footer {
            padding: 14px 20px 0 20px;
            font-size: 12px;
            color: rgba(255, 255, 255, 0.9);
            border-top: 1px solid rgba(255, 255, 255, 0.18);
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }

        .main-area {
            flex: 1;
            min-width: 0;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            padding: 18px 24px 14px 24px;
            overflow-x: hidden;
        }

        .page-footer {
            margin-top: 16px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 12.5px;
            color: #334155;
            font-weight: 500;
        }

        .card {
            background-color: var(--card-bg);
            border-radius: 14px;
            padding: 15px 18px;
            box-shadow: 0 3px 12px rgba(15, 23, 42, 0.05);
            border: 1px solid #E4E9F0;
            min-width: 0;
        }

        .insight-banner {
            background-color: var(--card-bg);
            border-radius: 14px;
            border-left: 9px solid var(--okabe-orange);
            padding: 14px 20px;
            box-shadow: 0 3px 12px rgba(15, 23, 42, 0.05);
            margin-bottom: 16px;
            display: flex;
            align-items: flex-start;
            gap: 14px;
            min-width: 0;
        }

        .insight-tag-box {
            width: 28px;
            height: 28px;
            border-radius: 8px;
            background-color: #FFF7E6;
            border: 1.5px solid var(--okabe-orange);
            color: #8A5A00;
            font-weight: 800;
            font-size: 13px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            margin-top: 2px;
        }

        .insight-headline {
            font-size: 17.5px;
            font-weight: 700;
            color: var(--okabe-black);
            margin-bottom: 4px;
        }

        .insight-body {
            font-size: 13.5px;
            color: #2D3748;
            line-height: 1.45;
        }

        .insight-badge {
            display: inline-block;
            background-color: #FFF7E6;
            color: #8A5A00;
            border: 1px solid var(--okabe-orange);
            font-weight: 700;
            font-size: 11px;
            padding: 1px 8px;
            border-radius: 6px;
            margin-right: 7px;
        }

        .dashboard-grid-aba1 {
            display: grid;
            grid-template-columns: 2.35fr 1fr;
            gap: 16px;
            align-items: stretch;
        }

        .left-column-aba1, .right-column-aba1 {
            display: flex;
            flex-direction: column;
            gap: 16px;
            min-width: 0;
        }

        .filters-row {
            display: grid;
            grid-template-columns: 1.15fr 1.15fr 1.1fr;
            gap: 14px;
        }

        .top-row-aba2 {
            display: grid;
            grid-template-columns: 1.1fr 1.1fr 1fr 1.35fr 1.35fr;
            gap: 14px;
            margin-bottom: 16px;
            align-items: stretch;
        }

        .top-row-aba3 {
            display: grid;
            grid-template-columns: 1.05fr 1.25fr 1.35fr 1.1fr;
            gap: 14px;
            margin-bottom: 16px;
            align-items: stretch;
        }

        .bottom-grid-2col {
            display: grid;
            grid-template-columns: 1.65fr 1fr;
            gap: 16px;
            align-items: stretch;
        }

        .filter-label {
            font-size: 13.5px;
            font-weight: 700;
            color: var(--okabe-black);
            margin-bottom: 8px;
            display: block;
        }

        .period-inputs {
            display: flex;
            gap: 8px;
            margin-bottom: 12px;
        }

        .period-box {
            width: 72px;
            padding: 5px 8px;
            border: 1px solid #CBD5E1;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 600;
            color: var(--okabe-black);
            background-color: #FFFFFF;
        }

        .search-input {
            width: 100%;
            padding: 7px 11px;
            border: 1px solid #CBD5E1;
            border-radius: 8px;
            font-size: 13px;
            margin-bottom: 8px;
            background-color: #F8FAFC;
        }

        .search-input:focus {
            outline: none;
            border-color: var(--okabe-blue);
            background-color: #FFFFFF;
        }

        .litros-grid {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 8px;
        }

        .litro-chip {
            display: flex;
            align-items: center;
            gap: 6px;
            background-color: #F1F5F9;
            border: 1px solid #CBD5E1;
            border-radius: 8px;
            padding: 4px 8px;
            font-size: 12px;
            font-weight: 600;
        }

        .litro-chip input {
            width: 62px;
            padding: 3px 6px;
            border: 1px solid #94A3B8;
            border-radius: 5px;
            font-size: 12.5px;
            font-weight: 700;
            text-align: right;
        }

        div.rc-slider .rc-slider-track,
        .dash-slider .rc-slider-track {
            background-color: #0072B2 !important;
            height: 4px !important;
        }

        div.rc-slider .rc-slider-rail,
        .dash-slider .rc-slider-rail {
            background-color: #CBD5E1 !important;
            height: 4px !important;
        }

        div.rc-slider .rc-slider-handle,
        .dash-slider .rc-slider-handle {
            border: 2.5px solid #0072B2 !important;
            background-color: #FFFFFF !important;
            width: 17px !important;
            height: 17px !important;
            margin-top: -6.5px !important;
        }

        .kpis-row {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 14px;
        }

        .kpi-card {
            background-color: var(--card-bg);
            border-radius: 14px;
            padding: 15px 18px 16px 18px;
            box-shadow: 0 3px 12px rgba(15, 23, 42, 0.05);
            border: 1px solid #E4E9F0;
            position: relative;
            overflow: hidden;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            min-width: 0;
        }

        .kpi-card-green {
            border-left: 6px solid var(--okabe-green);
        }

        .kpi-card-green::after {
            content: "";
            position: absolute;
            bottom: 0;
            left: 18%;
            right: 18%;
            height: 5px;
            background-color: var(--okabe-green);
            border-radius: 5px 5px 0 0;
        }

        .kpi-card-skyblue {
            border-left: 6px solid var(--okabe-skyblue);
        }

        .kpi-card-skyblue::after {
            content: "";
            position: absolute;
            bottom: 0;
            left: 18%;
            right: 18%;
            height: 5px;
            background-color: var(--okabe-skyblue);
            border-radius: 5px 5px 0 0;
        }

        .kpi-card-orange,
        .kpi-card-amber {
            border-left: 6px solid var(--okabe-orange);
        }

        .kpi-card-orange::after,
        .kpi-card-amber::after {
            content: "";
            position: absolute;
            bottom: 0;
            left: 18%;
            right: 18%;
            height: 5px;
            background-color: var(--okabe-orange);
            border-radius: 5px 5px 0 0;
        }

        .kpi-title {
            font-size: 13.5px;
            color: #1E293B;
            font-weight: 700;
            margin-bottom: 4px;
        }

        .kpi-value {
            font-size: 28px;
            font-weight: 800;
            color: var(--okabe-black);
            letter-spacing: -0.4px;
            white-space: nowrap;
        }

        .kpi-sub {
            font-size: 12px;
            color: #475569;
            margin-top: 3px;
            line-height: 1.35;
        }

        .card-title {
            font-size: 15.5px;
            font-weight: 700;
            color: var(--okabe-black);
            margin-bottom: 4px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }

        .card-subtitle {
            font-size: 12px;
            color: #64748B;
            margin-bottom: 10px;
            line-height: 1.35;
        }

        .styled-table-wrapper {
            max-height: 255px;
            overflow-y: auto;
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
            border-radius: 6px;
        }

        .styled-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 12.8px;
        }

        .styled-table thead th {
            background-color: #D9DEE4;
            color: var(--okabe-black);
            font-weight: 700;
            text-align: left;
            padding: 8px 9px;
            position: sticky;
            top: 0;
            z-index: 1;
            white-space: nowrap;
        }

        .styled-table thead th.num,
        .styled-table tbody td.num {
            text-align: right;
            white-space: nowrap;
        }

        .styled-table tbody td {
            padding: 7px 9px;
            border-bottom: 1px solid #E2E8F0;
            color: #1E293B;
        }

        .styled-table tbody tr:nth-child(even) {
            background-color: #F4F7FA;
        }

        .table-total-row {
            display: flex;
            justify-content: space-between;
            padding: 10px 10px 2px 10px;
            border-top: 2px solid #CBD5E1;
            font-weight: 800;
            font-size: 13.5px;
            color: var(--okabe-black);
            margin-top: 4px;
        }

        .loc-item {
            padding: 7px 10px;
            border-bottom: 1px solid #E2E8F0;
            cursor: pointer;
            font-size: 13px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            transition: background 0.15s;
        }

        .loc-item:nth-child(even) {
            background-color: #F1F5F9;
        }

        .loc-item:hover {
            background-color: #E0F2FE;
        }

        .loc-item.selected {
            background-color: var(--okabe-blue);
            color: #FFFFFF;
            font-weight: 700;
        }

        .rank-pill {
            display: inline-block;
            min-width: 26px;
            font-weight: 700;
            font-size: 12px;
            color: #0072B2;
            margin-right: 6px;
        }

        .loc-item.selected .rank-pill {
            color: #FFFFFF;
        }

        .scenario-pills {
            display: flex;
            gap: 5px;
            flex-wrap: wrap;
        }

        .pill-btn {
            padding: 4px 8px;
            border-radius: 6px;
            border: 1px solid #CBD5E1;
            background: #F8FAFC;
            font-size: 11.5px;
            font-weight: 600;
            cursor: pointer;
            color: #1E293B;
        }

        .pill-btn:hover {
            border-color: var(--okabe-blue);
            background: #E0F2FE;
        }

        .detail-link {
            color: var(--okabe-blue);
            text-decoration: none;
            font-weight: 600;
        }

        .detail-link:hover {
            text-decoration: underline;
        }

        .method-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 16px;
            margin-top: 14px;
        }

        .js-plotly-plot .gridlayer,
        .js-plotly-plot .zerolinelayer {
            display: none !important;
        }

        .prev-date-picker .DateRangePickerInput {
            display: flex !important;
            align-items: center;
            width: 100% !important;
        }

        .prev-date-picker .DateInput {
            width: 46% !important;
        }

        .prev-date-picker .DateInput_input {
            width: 100% !important;
            padding: 6px 4px !important;
            font-size: 12px !important;
        }

        .prev-date-picker .DateRangePickerInput_arrow {
            padding: 0 3px;
        }

        @media (max-width: 1200px) {
            .dashboard-grid-aba1,
            .top-row-aba2,
            .top-row-aba3,
            .bottom-grid-2col,
            .method-grid {
                grid-template-columns: 1fr;
            }

            .filters-row,
            .kpis-row {
                grid-template-columns: 1fr;
            }
        }

        @media (max-width: 768px) {
            .app-shell {
                flex-direction: column;
            }

            .sidebar,
            .sidebar.collapsed {
                width: 100%;
                min-width: 100%;
                padding: 12px 10px;
                box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
            }

            .sidebar.collapsed .sidebar-title-text,
            .sidebar.collapsed .nav-label,
            .sidebar.collapsed .sidebar-footer-text,
            .sidebar.collapsed .nav-sub-list {
                display: inline !important;
            }

            .sidebar.collapsed .nav-sub-list {
                display: flex !important;
            }

            .sidebar.collapsed .sidebar-header {
                justify-content: space-between;
                padding: 0 8px 12px 8px;
            }

            .sidebar.collapsed .nav-item,
            .sidebar.collapsed .nav-btn-toggle {
                justify-content: flex-start;
                padding: 11px 14px;
            }

            .sidebar-header {
                padding: 0 8px 12px 8px;
                font-size: 17px;
            }

            .nav-list {
                padding-left: 0;
                gap: 5px;
            }

            .sidebar.collapsed .nav-list {
                padding-left: 0;
            }

            .nav-item,
            .nav-btn-toggle {
                padding: 11px 14px;
                font-size: 14px;
                border-radius: 10px;
            }

            .nav-sub-item {
                border-radius: 8px;
            }

            .sidebar-footer {
                margin-top: 10px;
                padding: 10px 8px 2px 8px;
            }

            .main-area {
                padding: 10px 10px 14px 10px;
            }

            .card,
            .insight-banner,
            .kpi-card {
                padding: 12px 13px;
                border-radius: 12px;
            }

            .insight-banner {
                flex-direction: column;
                gap: 8px;
            }

            .insight-headline {
                font-size: 15.5px;
            }

            .kpi-card {
                flex-direction: column;
                align-items: flex-start;
            }

            .kpi-value {
                font-size: 22px;
                white-space: normal;
            }

            .card-title {
                font-size: 14px;
                flex-wrap: wrap;
            }

            .page-footer {
                flex-direction: column;
                gap: 6px;
                text-align: center;
                font-size: 12px;
            }
        }
    </style>
</head>
<body>
    {%app_entry%}
    <footer>
        {%config%}
        {%scripts%}
        {%renderer%}
    </footer>
</body>
</html>"""


SUB_ITENS_ANALISES = [
    {"label": "Calendário", "href": "/analises?aba=inicio", "chave": "inicio"},
    {"label": "Simulação", "href": "/simulacao", "chave": "simulacao"},
]


def serve_layout():
    return html.Div(
        className="app-shell",
        children=[
            dcc.Location(id="url-principal", refresh=False),
            dcc.Store(id="store-filtros-globais", storage_type="session"),
            dcc.Store(id="store-sidebar-colapsada", data=False),
            dcc.Store(id="store-submenu-analises", data=False),

            html.Aside(
                id="sidebar-container",
                className="sidebar",
                children=[
                    html.Div(
                        children=[
                            html.Div(
                                className="sidebar-header",
                                children=[
                                    html.Span("MENU", className="sidebar-title-text"),
                                    html.Button(
                                        icone_svg("menu", 22),
                                        id="btn-toggle-sidebar",
                                        n_clicks=0,
                                        title="Abrir/fechar menu lateral",
                                        className="toggle-btn",
                                    ),
                                ],
                            ),
                            html.Nav(
                                id="sidebar-nav-links",
                                className="nav-list",
                            ),
                        ]
                    ),
                    html.Div(
                        className="sidebar-footer",
                        children=[
                            html.Span("ANP", style={"fontWeight": "800"}),
                            html.Span(" | Preditivo UFPB", className="sidebar-footer-text"),
                        ],
                    ),
                ],
            ),

            html.Main(
                className="main-area",
                children=[
                    html.Div(dash.page_container, style={"flex": "1"}),
                    html.Footer(
                        className="page-footer",
                        children=[
                            dcc.Link(
                                "Metodologia e Limitações do Modelo",
                                href="/metodologia",
                                className="detail-link",
                            ),
                            html.Span(obter_periodo_cobertura()),
                        ],
                    ),
                ],
            ),
        ],
    )


app.layout = serve_layout


@app.callback(
    Output("store-sidebar-colapsada", "data"),
    Output("sidebar-container", "className"),
    Input("btn-toggle-sidebar", "n_clicks"),
    State("store-sidebar-colapsada", "data"),
    prevent_initial_call=True,
)
def alternar_menu_lateral(n_clicks, colapsada):
    novo_estado = not bool(colapsada)
    classe = "sidebar collapsed" if novo_estado else "sidebar"
    return novo_estado, classe


@app.callback(
    Output("store-submenu-analises", "data"),
    Input("btn-toggle-submenu-analises", "n_clicks"),
    State("store-submenu-analises", "data"),
    prevent_initial_call=True,
)
def alternar_submenu_analises(n_clicks, submenu_aberto):
    if not n_clicks:
        return dash.no_update

    return not bool(submenu_aberto)


@app.callback(
    Output("sidebar-nav-links", "children"),
    Input("url-principal", "pathname"),
    Input("url-principal", "search"),
    Input("store-submenu-analises", "data"),
)
def atualizar_navegacao(pathname: str, search: str, submenu_aberto: bool):
    pathname = pathname or "/"
    search = search or ""
    submenu_aberto = bool(submenu_aberto)

    params = parse_qs(search.lstrip("?"))

    params_limpos = {
        k: v
        for k, v in params.items()
        if k not in ("aba", "rel_id", "data", "d_ini", "d_fim", "tipo")
    }

    query_filtros = (
        f"?{urlencode(params_limpos, doseq=True)}"
        if params_limpos
        else ""
    )

    aba_param = (params.get("aba") or ["inicio"])[0]

    em_analises = pathname in (
        "/analises",
        "/simulacao",
    )

    sub_ativa = None

    if pathname == "/simulacao":
        sub_ativa = "simulacao"
    elif pathname == "/analises":
        sub_ativa = (
            aba_param
            if aba_param in ("inicio", "inserir", "relatorios")
            else "inicio"
        )

    sub_links = []

    for sub in SUB_ITENS_ANALISES:
        ativo_sub = sub_ativa == sub["chave"]

        href_sub = (
            f"{sub['href']}{query_filtros}"
            if sub["chave"] == "simulacao"
            else sub["href"]
        )

        sub_links.append(
            dcc.Link(
                [
                    html.Span(className="nav-sub-dot"),
                    html.Span(sub["label"], className="nav-label"),
                ],
                href=href_sub,
                title=sub["label"],
                className=(
                    "nav-sub-item active"
                    if ativo_sub
                    else "nav-sub-item"
                ),
            )
        )

    if em_analises and not submenu_aberto:
        classe_btn_analises = "nav-btn-toggle active"
    elif submenu_aberto:
        classe_btn_analises = "nav-btn-toggle expanded"
    else:
        classe_btn_analises = "nav-btn-toggle"

    return [
        dcc.Link(
            [
                html.Span("AG", className="nav-badge-icon"),
                html.Span("Análise Geral", className="nav-label"),
            ],
            href=f"/{query_filtros}",
            title="Análise Geral",
            className=(
                "nav-item active"
                if pathname == "/"
                else "nav-item"
            ),
        ),

        html.Button(
            id="btn-toggle-submenu-analises",
            n_clicks=0,
            title="Expandir/recolher subáreas de Análises",
            className=classe_btn_analises,
            children=[
                html.Span(
                    style={
                        "display": "flex",
                        "alignItems": "center",
                        "gap": "12px",
                    },
                    children=[
                        html.Span("AN", className="nav-badge-icon"),
                        html.Span("Análises", className="nav-label"),
                    ],
                ),
                html.Span(
                    "▾" if submenu_aberto else "▸",
                    className="nav-label nav-triangle",
                ),
            ],
        ),

        html.Div(
            className="nav-sub-list",
            style=(
                {"display": "flex"}
                if submenu_aberto
                else {"display": "none"}
            ),
            children=sub_links,
        ),

        dcc.Link(
            [
                html.Span("PR", className="nav-badge-icon"),
                html.Span("Previsão", className="nav-label"),
            ],
            href=f"/previsao{query_filtros}",
            title="Previsão",
            className=(
                "nav-item active"
                if pathname == "/previsao"
                else "nav-item"
            ),
        ),
    ]


app.clientside_callback(
    """
    function(query) {
        if (query && window.location.search !== query) {
            window.history.replaceState(
                null,
                "",
                window.location.pathname + query
            );
        }

        return window.dash_clientside.no_update;
    }
    """,
    Output("store-filtros-globais", "data"),
    Input("store-filtros-globais", "modified_timestamp"),
)


if __name__ == "__main__":
    porta = int(os.environ.get("PORT", 8050))
    app.run(debug=True, host="0.0.0.0", port=porta)