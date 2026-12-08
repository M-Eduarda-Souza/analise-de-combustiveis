from functools import lru_cache
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

from core.database import formatar_lugar_pt

ROOT_DIR = Path(__file__).resolve().parents[2]
PARQUET_PATH = ROOT_DIR / "dados" / "processado" / "anp_versao_final_consolidado.parquet"
MODELO_PATH = ROOT_DIR / "artefatos_modelo" / "modelo_final_anp.joblib"

NOMES_CURTOS = {
    "OLEO DIESEL": "Diesel",
    "OLEO DIESEL S10": "Diesel S10",
    "GASOLINA COMUM": "Gasolina",
    "GASOLINA ADITIVADA": "Gasolina Aditivada",
    "GNV": "GNV",
    "ETANOL HIDRATADO": "Etanol",
}

MESES_PT = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}

CHAVES_SERIE = ["nivel_geografico", "regiao", "uf", "municipio", "produto"]

FEATURES_NUMERICAS = [
    "retorno_1sem", "retorno_2sem", "retorno_4sem", "aceleracao_retorno",
    "razao_preco_mm4", "razao_preco_mm8", "volatilidade_4sem",
    "mes", "sin_semana", "cos_semana", "amplitude_relativa", "coef_var_revenda",
]


def _preparar_serie(grupo: pd.DataFrame, features_entrada: list[str]) -> dict | None:
    grupo = grupo.sort_values("data_inicial").drop_duplicates("data_inicial").copy()
    grupo = grupo.dropna(subset=["data_inicial", "preco_medio_revenda"])

    if len(grupo) < 5:
        return None

    datas = pd.to_datetime(grupo["data_inicial"], errors="coerce").dropna().sort_values()

    if len(datas) < 5:
        return None

    dias_anterior = (datas.iloc[-1] - datas.iloc[-2]).days
    dias_tres_semanas = (datas.iloc[-1] - datas.iloc[-4]).days

    if not 6 <= dias_anterior <= 8 or not 20 <= dias_tres_semanas <= 22:
        return None

    linha_atual = grupo.iloc[-1]

    precos = pd.to_numeric(
        grupo["preco_medio_revenda"],
        errors="coerce"
    ).dropna().astype(float)

    if len(precos) < 5:
        return None

    preco_atual = float(precos.iloc[-1])
    lag_1 = float(precos.iloc[-2])
    lag_2 = float(precos.iloc[-3])
    lag_4 = float(precos.iloc[-5])

    if min(preco_atual, lag_1, lag_2, lag_4) <= 0:
        return None

    retorno_1sem = (preco_atual - lag_1) / lag_1
    retorno_2sem = (lag_1 - lag_2) / lag_2
    retorno_4sem = (preco_atual - lag_4) / lag_4

    mm4 = float(precos.tail(4).mean())
    std4 = float(precos.tail(4).std())
    mm8 = float(precos.tail(8).mean())

    if mm4 <= 0 or mm8 <= 0:
        return None

    data_base = pd.Timestamp(linha_atual["data_inicial"])
    data_previsao = data_base + pd.Timedelta(days=7)
    semana = int(data_base.isocalendar().week)

    features = {
        "retorno_1sem": retorno_1sem,
        "retorno_2sem": retorno_2sem,
        "retorno_4sem": retorno_4sem,
        "aceleracao_retorno": retorno_1sem - retorno_2sem,
        "razao_preco_mm4": preco_atual / mm4,
        "razao_preco_mm8": preco_atual / mm8,
        "volatilidade_4sem": std4 / mm4 if np.isfinite(std4) else np.nan,
        "mes": int(data_base.month),
        "sin_semana": float(np.sin(2 * np.pi * semana / 52.0)),
        "cos_semana": float(np.cos(2 * np.pi * semana / 52.0)),
        "amplitude_relativa": np.nan,
        "coef_var_revenda": np.nan,
        "regiao": str(linha_atual.get("regiao", "BRASIL")),
        "uf": str(linha_atual.get("uf", "BRASIL")),
        "produto": str(linha_atual.get("produto", "")),
    }

    if {"preco_maximo_revenda", "preco_minimo_revenda"}.issubset(grupo.columns):
        preco_max = pd.to_numeric(
            pd.Series([linha_atual.get("preco_maximo_revenda")]),
            errors="coerce"
        ).iloc[0]

        preco_min = pd.to_numeric(
            pd.Series([linha_atual.get("preco_minimo_revenda")]),
            errors="coerce"
        ).iloc[0]

        if pd.notna(preco_max) and pd.notna(preco_min) and preco_atual > 0:
            features["amplitude_relativa"] = (
                float(preco_max) - float(preco_min)
            ) / preco_atual

    if "desvio_padrao_revenda" in grupo.columns:
        desvio = pd.to_numeric(
            pd.Series([linha_atual.get("desvio_padrao_revenda")]),
            errors="coerce"
        ).iloc[0]

        if pd.notna(desvio) and preco_atual > 0:
            features["coef_var_revenda"] = float(desvio) / preco_atual

    registro = {
        "nivel_geografico": str(linha_atual["nivel_geografico"]),
        "regiao": str(linha_atual["regiao"]),
        "uf": str(linha_atual["uf"]),
        "municipio": str(linha_atual["municipio"]),
        "produto": str(linha_atual["produto"]),
        "produto_curto": NOMES_CURTOS.get(
            str(linha_atual["produto"]),
            str(linha_atual["produto"])
        ),
        "preco_atual": preco_atual,
        "data_base": data_base,
        "data_previsao": data_previsao,
        "features": {
            nome: features.get(nome, np.nan)
            for nome in features_entrada
        },
    }

    return registro


@lru_cache(maxsize=1)
def _gerar_previsoes_cache() -> pd.DataFrame:
    if not PARQUET_PATH.exists():
        raise FileNotFoundError(
            f"Base consolidada não encontrada: {PARQUET_PATH}"
        )

    if not MODELO_PATH.exists():
        raise FileNotFoundError(
            f"Artefato do modelo não encontrado: {MODELO_PATH}"
        )

    df = pd.read_parquet(PARQUET_PATH)
    artefato = joblib.load(MODELO_PATH)

    info_modelo = artefato.get(
        "modelos_por_nivel", {}
    ).get("MUNICIPIO")

    if not info_modelo:
        raise ValueError(
            "O artefato não contém um modelo selecionado para o nível MUNICIPIO."
        )

    df["data_inicial"] = pd.to_datetime(
        df["data_inicial"],
        errors="coerce"
    )

    df["preco_medio_revenda"] = pd.to_numeric(
        df["preco_medio_revenda"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["data_inicial", "preco_medio_revenda", "produto"]
    )

    df = df[
        df["nivel_geografico"].astype(str).str.upper() == "MUNICIPIO"
    ]

    df = df[
        df["produto"].isin(
            artefato.get("combustiveis", list(NOMES_CURTOS.keys()))
        )
    ].copy()

    if df.empty:
        raise ValueError(
            "A base não contém registros municipais dos combustíveis previstos pelo modelo."
        )

    for coluna in ["regiao", "uf", "municipio"]:
        df[coluna] = df[coluna].fillna("BRASIL").astype(str)

    data_maxima = df["data_inicial"].max()
    corte_recencia = data_maxima - pd.Timedelta(days=7)

    features_entrada = list(
        info_modelo.get("features_entrada") or []
    )

    pipeline = info_modelo.get("pipeline")
    nome_modelo = str(
        info_modelo.get("nome_modelo") or "Modelo selecionado"
    )

    registros = []

    for _, grupo in df.groupby(
        CHAVES_SERIE,
        sort=False,
        dropna=False
    ):
        registro = _preparar_serie(
            grupo,
            features_entrada
        )

        if registro is None:
            continue

        if registro["data_base"] < corte_recencia:
            continue

        registros.append(registro)

    if not registros:
        raise ValueError(
            "Não há séries municipais recentes com histórico semanal suficiente para gerar previsões."
        )

    if pipeline is None:
        retornos_previstos = np.zeros(
            len(registros),
            dtype=float
        )

        metodo = "Persistência (Baseline selecionado na validação)"

    else:
        matriz = pd.DataFrame(
            [r["features"] for r in registros],
            columns=features_entrada
        )

        retornos_previstos = np.asarray(
            pipeline.predict(matriz),
            dtype=float
        ).reshape(-1)

        metodo = nome_modelo

    linhas = []

    for registro, retorno in zip(
        registros,
        retornos_previstos
    ):
        preco_previsto = registro["preco_atual"] * (
            1.0 + float(retorno)
        )

        if not np.isfinite(preco_previsto) or preco_previsto <= 0:
            continue

        linhas.append({
            "uf": registro["uf"],
            "municipio": registro["municipio"],
            "produto": registro["produto"],
            "produto_curto": registro["produto_curto"],
            "data_base": registro["data_base"],
            "data_previsao": registro["data_previsao"],
            "preco_atual": registro["preco_atual"],
            "retorno_previsto_pct": float(retorno) * 100.0,
            "preco_previsto": float(preco_previsto),
            "modelo_utilizado": metodo,
        })

    resultado = pd.DataFrame(linhas)

    if resultado.empty:
        raise ValueError(
            "O modelo não produziu preços futuros positivos para as séries municipais disponíveis."
        )

    resultado["uf_fmt"] = resultado["uf"].map(
        lambda x: formatar_lugar_pt(x, is_uf=True)
    )

    resultado["municipio_fmt"] = resultado["municipio"].map(
        lambda x: formatar_lugar_pt(x, is_uf=False)
    )

    resultado["mes_ano"] = resultado["data_previsao"].map(
        lambda d: (
            f"{MESES_PT[pd.Timestamp(d).month]}/"
            f"{pd.Timestamp(d).year}"
        )
    )

    resultado["gasto_por_100_litros"] = (
        resultado["preco_previsto"] * 100.0
    )

    return resultado.sort_values(
        ["data_previsao", "preco_previsto"],
        ascending=[True, False]
    ).reset_index(drop=True)


def carregar_previsoes_futuras() -> pd.DataFrame:
    return _gerar_previsoes_cache().copy()