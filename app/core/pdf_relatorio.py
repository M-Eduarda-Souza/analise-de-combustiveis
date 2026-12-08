from datetime import datetime
import pandas as pd
from fpdf import FPDF


def _txt(valor) -> str:
    """Normaliza texto para codificação Latin-1 suportada pelo FPDF padrão."""
    s = str(valor or "")
    substituicoes = {
        "—": "-",
        "–": "-",
        "•": "*",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "…": "...",
        "\u00a0": " ",
    }
    for orig, dest in substituicoes.items():
        s = s.replace(orig, dest)
    return s.encode("latin-1", errors="replace").decode("latin-1")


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


class RelatorioPDF(FPDF):
    def __init__(self, titulo_doc: str, subtitulo_doc: str):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.titulo_doc = _txt(titulo_doc)
        self.subtitulo_doc = _txt(subtitulo_doc)
        self.set_auto_page_break(auto=True, margin=16)

    def header(self):
        self.set_fill_color(0, 114, 178)  # Okabe-Ito Blue #0072B2
        self.rect(0, 0, 210, 25, "F")

        self.set_xy(12, 5.5)
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(255, 255, 255)
        self.cell(0, 6, self.titulo_doc, new_x="LMARGIN", new_y="NEXT")

        self.set_x(12)
        self.set_font("Helvetica", "", 8.8)
        self.set_text_color(230, 242, 252)
        self.cell(0, 5, self.subtitulo_doc, new_x="LMARGIN", new_y="NEXT")

        self.set_y(30)
        self.set_text_color(15, 23, 42)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        gerado = datetime.now().strftime("%d/%m/%Y %H:%M")
        self.cell(
            0,
            6,
            _txt(f"ANP Preditivo | UFPB - Emitido em {gerado} | Página {self.page_no()}/{{nb}}"),
            align="C",
        )


def _desenhar_caixa_kpi(pdf: RelatorioPDF, x: float, y: float, w: float, h: float, titulo: str, valor: str, sub: str, cor_borda: tuple[int, int, int]):
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(x, y, w, h, "DF")

    pdf.set_fill_color(*cor_borda)
    pdf.rect(x, y, 2.2, h, "F")

    pdf.set_xy(x + 4, y + 2.2)
    pdf.set_font("Helvetica", "B", 7.8)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(w - 5, 4, _txt(titulo), new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(x + 4)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(w - 5, 5.5, _txt(valor), new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(x + 4)
    pdf.set_font("Helvetica", "", 7.2)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(w - 5, 4, _txt(sub))


def gerar_pdf_relatorio_bytes(
    titulo: str,
    periodo_label: str,
    quem_filtro: str,
    data_ref_br: str,
    df_registros: pd.DataFrame,
    df_comparacao: pd.DataFrame | None = None,
    periodo_comp_label: str | None = None,
) -> bytes:
    """
    Gera os bytes de um relatório executivo em PDF com:
    - KPIs gerais e do Dia de Referência
    - Resumo por tipo de combustível (período atual)
    - Seção comparativa (quando df_comparacao é fornecido para relatórios mensais/semanais)
    - Detalhamento cronológico dos abastecimentos
    """
    subtitulo = f"Período: {periodo_label} | Dia de Referência: {data_ref_br} | Responsável: {quem_filtro or 'Todos'}"
    pdf = RelatorioPDF(titulo_doc=titulo, subtitulo_doc=subtitulo)
    pdf.alias_nb_pages()
    pdf.add_page()

    if df_registros is None or df_registros.empty:
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 10, _txt("Nenhum abastecimento registrado para o filtro selecionado."))
        return bytes(pdf.output())

    total_pago = float(df_registros["valor_pago_total"].sum())
    total_anp = float(df_registros["valor_esperado_anp"].sum())
    total_litros = float(df_registros["litros"].sum())
    preco_medio = total_pago / total_litros if total_litros > 0 else 0.0
    diff_anp = total_pago - total_anp
    pct_anp = (diff_anp / total_anp * 100.0) if total_anp > 0 else 0.0

    # KPIs principais (4 cartões na mesma linha)
    y0 = pdf.get_y()
    larg_card = 44.5
    gap = 2.6
    _desenhar_caixa_kpi(
        pdf, 12, y0, larg_card, 18.5,
        "Total Pago", _fmt_rs(total_pago), f"{len(df_registros)} abastecimento(s)",
        (0, 114, 178),
    )
    _desenhar_caixa_kpi(
        pdf, 12 + (larg_card + gap), y0, larg_card, 18.5,
        "Referência ANP", _fmt_rs(total_anp), f"Desvio: {_fmt_rs(diff_anp)} ({_fmt_pct(pct_anp)})",
        (0, 158, 115) if diff_anp <= 0 else (213, 94, 0),
    )
    _desenhar_caixa_kpi(
        pdf, 12 + 2 * (larg_card + gap), y0, larg_card, 18.5,
        "Volume Abastecido", f"{_fmt_num(total_litros, 1)} L", f"Média: {_fmt_rs(preco_medio)}/L",
        (86, 180, 233),
    )

    df_dia_ref = df_registros[df_registros["data_br"] == data_ref_br]
    gasto_dia = float(df_dia_ref["valor_pago_total"].sum()) if not df_dia_ref.empty else 0.0
    litros_dia = float(df_dia_ref["litros"].sum()) if not df_dia_ref.empty else 0.0
    _desenhar_caixa_kpi(
        pdf, 12 + 3 * (larg_card + gap), y0, larg_card, 18.5,
        "Dia de Referência", _fmt_rs(gasto_dia), f"{data_ref_br} ({_fmt_num(litros_dia, 1)} L)",
        (230, 159, 0),
    )

    pdf.set_y(y0 + 23)

    # Seção 1: Resumo por Combustível (Período Atual)
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 6.5, _txt("1. Gastos e Volume por Tipo de Combustível (Período Atual)"), new_x="LMARGIN", new_y="NEXT")

    grp_atual = (
        df_registros.groupby("produto_curto", as_index=False)
        .agg(
            qtd=("id", "count"),
            litros=("litros", "sum"),
            pago=("valor_pago_total", "sum"),
            anp=("valor_esperado_anp", "sum"),
        )
        .sort_values("pago", ascending=False)
    )
    grp_atual["pm_pago"] = grp_atual["pago"] / grp_atual["litros"].replace(0, pd.NA)
    grp_atual["diff_anp"] = grp_atual["pago"] - grp_atual["anp"]

    headers_1 = ["Combustível", "Qtd", "Litros (L)", "Preço Médio", "Total Pago", "Ref. ANP", "Dif. ANP"]
    widths_1 = [44, 14, 24, 26, 28, 26, 24]

    pdf.set_fill_color(217, 222, 228)
    pdf.set_font("Helvetica", "B", 8)
    for h_txt, w in zip(headers_1, widths_1):
        align = "L" if h_txt == "Combustível" else "R"
        pdf.cell(w, 6.5, _txt(h_txt), border=1, align=align, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    for idx, r in grp_atual.iterrows():
        fill = idx % 2 == 1
        pdf.set_fill_color(248, 250, 252)
        vals = [
            str(r["produto_curto"]),
            str(int(r["qtd"])),
            _fmt_num(r["litros"], 2),
            f"{_fmt_rs(r['pm_pago'])}/L" if pd.notna(r["pm_pago"]) else "-",
            _fmt_rs(r["pago"]),
            _fmt_rs(r["anp"]),
            _fmt_rs(r["diff_anp"]),
        ]
        for i_col, (val, w) in enumerate(zip(vals, widths_1)):
            align = "L" if i_col == 0 else "R"
            pdf.cell(w, 6, _txt(val), border=1, align=align, fill=fill)
        pdf.ln()

    pdf.ln(4)

    # Seção 2: Comparativo entre Períodos (se fornecido)
    if periodo_comp_label:
        pdf.set_font("Helvetica", "B", 10.5)
        pdf.set_text_color(0, 114, 178)
        pdf.cell(
            0,
            6.5,
            _txt(f"2. Comparativo de Evolução: {periodo_label} vs. {periodo_comp_label}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.set_text_color(15, 23, 42)

        has_comp = df_comparacao is not None and not df_comparacao.empty
        comp_pago = float(df_comparacao["valor_pago_total"].sum()) if has_comp else 0.0
        comp_litros = float(df_comparacao["litros"].sum()) if has_comp else 0.0
        comp_pm = (comp_pago / comp_litros) if comp_litros > 0 else 0.0

        delta_pago = total_pago - comp_pago
        pct_pago = (delta_pago / comp_pago * 100.0) if comp_pago > 0 else (100.0 if total_pago > 0 else 0.0)
        delta_litros = total_litros - comp_litros
        delta_pm = preco_medio - comp_pm

        pdf.set_font("Helvetica", "", 8.5)
        resumo_comp = (
            f"Gasto Atual: {_fmt_rs(total_pago)} | Gasto Comparado ({periodo_comp_label}): {_fmt_rs(comp_pago)} | "
            f"Variação: {_fmt_rs(delta_pago)} ({_fmt_pct(pct_pago)}) | "
            f"Dif. Volume: {_fmt_num(delta_litros, 1)} L | Dif. Preço Médio: {_fmt_rs(delta_pm)}/L"
        )
        pdf.multi_cell(0, 5, _txt(resumo_comp))
        pdf.ln(1.5)

        if has_comp:
            grp_comp = (
                df_comparacao.groupby("produto_curto", as_index=False)
                .agg(litros_comp=("litros", "sum"), pago_comp=("valor_pago_total", "sum"))
            )
        else:
            grp_comp = pd.DataFrame(columns=["produto_curto", "litros_comp", "pago_comp"])

        df_merge = pd.merge(
            grp_atual[["produto_curto", "pago", "litros", "pm_pago"]],
            grp_comp,
            on="produto_curto",
            how="outer",
        ).fillna(0.0)
        df_merge["pm_comp"] = df_merge.apply(
            lambda x: (x["pago_comp"] / x["litros_comp"]) if x["litros_comp"] > 0 else 0.0, axis=1
        )
        df_merge["dif_pago"] = df_merge["pago"] - df_merge["pago_comp"]
        df_merge["var_pct"] = df_merge.apply(
            lambda x: ((x["dif_pago"] / x["pago_comp"]) * 100.0) if x["pago_comp"] > 0 else (100.0 if x["pago"] > 0 else 0.0),
            axis=1,
        )

        headers_2 = ["Combustível", "Gasto Atual", "Gasto Comp.", "Dif. (R$)", "Var. (%)", "PM Atual", "PM Comp."]
        widths_2 = [42, 26, 26, 25, 19, 24, 24]

        pdf.set_fill_color(217, 222, 228)
        pdf.set_font("Helvetica", "B", 7.8)
        for h_txt, w in zip(headers_2, widths_2):
            align = "L" if h_txt == "Combustível" else "R"
            pdf.cell(w, 6, _txt(h_txt), border=1, align=align, fill=True)
        pdf.ln()

        pdf.set_font("Helvetica", "", 7.8)
        for idx, r in df_merge.iterrows():
            fill = idx % 2 == 1
            pdf.set_fill_color(248, 250, 252)
            vals = [
                str(r["produto_curto"]),
                _fmt_rs(r["pago"]),
                _fmt_rs(r["pago_comp"]),
                _fmt_rs(r["dif_pago"]),
                _fmt_pct(r["var_pct"]),
                f"{_fmt_rs(r['pm_pago'])}/L" if r["pm_pago"] > 0 else "-",
                f"{_fmt_rs(r['pm_comp'])}/L" if r["pm_comp"] > 0 else "-",
            ]
            for i_col, (val, w) in enumerate(zip(vals, widths_2)):
                align = "L" if i_col == 0 else "R"
                pdf.cell(w, 5.8, _txt(val), border=1, align=align, fill=fill)
            pdf.ln()

        pdf.ln(4)
        titulo_sec_detalhe = "3. Registros Detalhados do Período Atual"
    else:
        titulo_sec_detalhe = "2. Registros Detalhados do Período"

    # Seção Final: Registros Detalhados
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 6.5, _txt(titulo_sec_detalhe), new_x="LMARGIN", new_y="NEXT")

    headers_3 = ["Data", "Município", "Combustível", "Litros", "Pago (R$)", "Ref. ANP", "Responsável"]
    widths_3 = [21, 38, 34, 18, 24, 23, 28]

    pdf.set_fill_color(217, 222, 228)
    pdf.set_font("Helvetica", "B", 7.6)
    for h_txt, w in zip(headers_3, widths_3):
        align = "R" if h_txt in ("Litros", "Pago (R$)", "Ref. ANP") else "L"
        pdf.cell(w, 6, _txt(h_txt), border=1, align=align, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 7.5)
    df_ord = df_registros.sort_values(["data_str", "id"], ascending=[True, True])
    for idx, r in df_ord.iterrows():
        fill = idx % 2 == 1
        pdf.set_fill_color(248, 250, 252)
        vals = [
            str(r["data_br"]),
            str(r["municipio_fmt"])[:22],
            str(r["produto_curto"])[:19],
            _fmt_num(r["litros"], 2),
            _fmt_rs(r["valor_pago_total"]),
            _fmt_rs(r["valor_esperado_anp"]),
            str(r["quem_abasteceu"])[:16],
        ]
        for i_col, (val, w) in enumerate(zip(vals, widths_3)):
            align = "R" if i_col in (3, 4, 5) else "L"
            pdf.cell(w, 5.6, _txt(val), border=1, align=align, fill=fill)
        pdf.ln()

    return bytes(pdf.output())