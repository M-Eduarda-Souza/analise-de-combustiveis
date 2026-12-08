import re
import sqlite3
import unicodedata
from contextlib import closing
from datetime import datetime
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
DB_PATH = ROOT_DIR / "dados" / "processado" / "anp_dashboard.db"
PARQUET_PATH = ROOT_DIR / "dados" / "processado" / "anp_versao_final_consolidado.parquet"
PRED_CSV_PATH = ROOT_DIR / "artefatos_modelo" / "previsoes_teste_2026.csv"
IMP_CSV_PATH = ROOT_DIR / "artefatos_modelo" / "importancia_variaveis.csv"
SEL_CSV_PATH = ROOT_DIR / "artefatos_modelo" / "selecao_por_nivel_2026.csv"

SCHEMA_VERSAO = "v4_acentos_titlecase"

MESES_PT = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}

MESES_PT_INV = {v.lower(): k for k, v in MESES_PT.items()}

NOMES_CURTOS = {
    "OLEO DIESEL": "Diesel",
    "OLEO DIESEL S10": "Diesel S10",
    "GASOLINA COMUM": "Gasolina",
    "GASOLINA ADITIVADA": "Gasolina Aditivada",
    "GNV": "GNV",
    "ETANOL HIDRATADO": "Etanol",
}

COMBUSTIVEIS_VALIDOS = list(NOMES_CURTOS.keys())

MAPA_UFS_PT = {
    "ACRE": "Acre",
    "ALAGOAS": "Alagoas",
    "AMAPA": "Amapá",
    "AMAZONAS": "Amazonas",
    "BAHIA": "Bahia",
    "CEARA": "Ceará",
    "DISTRITO FEDERAL": "Distrito Federal",
    "ESPIRITO SANTO": "Espírito Santo",
    "GOIAS": "Goiás",
    "MARANHAO": "Maranhão",
    "MATO GROSSO": "Mato Grosso",
    "MATO GROSSO DO SUL": "Mato Grosso do Sul",
    "MINAS GERAIS": "Minas Gerais",
    "PARA": "Pará",
    "PARAIBA": "Paraíba",
    "PARANA": "Paraná",
    "PERNAMBUCO": "Pernambuco",
    "PIAUI": "Piauí",
    "RIO DE JANEIRO": "Rio de Janeiro",
    "RIO GRANDE DO NORTE": "Rio Grande do Norte",
    "RIO GRANDE DO SUL": "Rio Grande do Sul",
    "RONDONIA": "Rondônia",
    "RORAIMA": "Roraima",
    "SANTA CATARINA": "Santa Catarina",
    "SAO PAULO": "São Paulo",
    "SERGIPE": "Sergipe",
    "TOCANTINS": "Tocantins",
}

_PALAVRAS_ACENTUADAS = {
    "SAO": "São", "JOAO": "João", "JOSE": "José", "ANTONIO": "Antônio",
    "SANTO": "Santo", "SANTA": "Santa", "BARBARA": "Bárbara", "MONICA": "Mônica",
    "ANDRE": "André", "SEBASTIAO": "Sebastião", "CRISTOVAO": "Cristóvão",
    "GONCALO": "Gonçalo", "CAETANO": "Caetano", "MARIA": "Maria", "PAULO": "Paulo",
    "INDIOS": "Índios", "SAPE": "Sapé", "ESPERANCA": "Esperança", "CUITE": "Cuité",
    "PICUI": "Picuí", "SOLANEA": "Solânea", "BOQUEIRAO": "Boqueirão",
    "BRASILIA": "Brasília", "GOIANIA": "Goiânia", "BELEM": "Belém", "MACEIO": "Maceió",
    "CUIABA": "Cuiabá", "VITORIA": "Vitória", "MACAPA": "Macapá", "MARABA": "Marabá",
    "SANTAREM": "Santarém", "ILHEUS": "Ilhéus", "JEQUIE": "Jequié",
    "CAMACARI": "Camaçari", "EUNAPOLIS": "Eunápolis", "CAICO": "Caicó",
    "MOSSORO": "Mossoró", "MARACANAU": "Maracanaú", "CODO": "Codó",
    "PARNAIBA": "Parnaíba", "NITEROI": "Niterói", "IGUACU": "Iguaçu",
    "PETROPOLIS": "Petrópolis", "MACAE": "Macaé", "MAGE": "Magé",
    "ITABORAI": "Itaboraí", "TERESOPOLIS": "Teresópolis", "MARICA": "Maricá",
    "RIBEIRAO": "Ribeirão", "MAUA": "Mauá", "JUNDIAI": "Jundiaí",
    "CARAPICUIBA": "Carapicuíba", "GUARUJA": "Guarujá", "TAUBATE": "Taubaté",
    "TABOAO": "Taboão", "SUMARE": "Sumaré", "MARILIA": "Marília",
    "JACAREI": "Jacareí", "HORTOLANDIA": "Hortolândia", "ARACATUBA": "Araçatuba",
    "BRAGANCA": "Bragança", "GUACU": "Guaçu", "CUBATAO": "Cubatão",
    "SERTAOZINHO": "Sertãozinho", "TATUI": "Tatuí", "GUARATINGUETA": "Guaratinguetá",
    "JAU": "Jaú", "PAULINIA": "Paulínia", "MAIRIPORA": "Mairiporã",
    "CACAPAVA": "Caçapava", "MATAO": "Matão", "PIRASSUNUNGA": "Pirassununga",
    "FERNANDOPOLIS": "Fernandópolis", "LENCOIS": "Lençóis", "PERUIBE": "Peruíbe",
    "TUPA": "Tupã", "PENAPOLIS": "Penápolis", "OLIMPIA": "Olímpia",
    "JAGUARIUNA": "Jaguariúna", "JORDAO": "Jordão", "ITANHAEM": "Itanhaém",
    "MARINGA": "Maringá", "PINHAIS": "Pinhais", "PARANAGUA": "Paranaguá",
    "ARAUCARIA": "Araucária", "CAMBE": "Cambé", "MOURAO": "Mourão",
    "BELTRAO": "Beltrão", "PARANAVAI": "Paranavaí", "TELEMACO": "Telêmaco",
    "ROLANDIA": "Rolândia", "UNIAO": "União", "IBIPORA": "Ibiporã",
    "PRUDENTOPOLIS": "Prudentópolis", "CORNELIO": "Cornélio", "PROCOPIO": "Procópio",
    "CANDIDO": "Cândido", "FLORIANOPOLIS": "Florianópolis", "CHAPECO": "Chapecó",
    "ITAJAI": "Itajaí", "CRICIUMA": "Criciúma", "JARAGUA": "Jaraguá",
    "PALHOCA": "Palhoça", "BALNEARIO": "Balneário", "TUBARAO": "Tubarão",
    "CACADOR": "Caçador", "CONCORDIA": "Concórdia", "ARARANGUA": "Araranguá",
    "BIGUACU": "Biguaçu", "ICARA": "Içara", "XANXERE": "Xanxerê",
    "GRAVATAI": "Gravataí", "VIAMAO": "Viamão", "BAGE": "Bagé",
    "GONCALVES": "Gonçalves", "GUAIBA": "Guaíba", "IJUI": "Ijuí",
    "ANGELO": "Ângelo", "VENANCIO": "Venâncio", "CAMAQUA": "Camaquã",
    "BORJA": "Borja", "PAROBE": "Parobé", "CANGUCU": "Canguçu",
    "TRAMANDAI": "Tramandaí", "OSORIO": "Osório", "CAPAO": "Capão",
    "TRES": "Três", "CORUMBA": "Corumbá", "PORA": "Porã",
    "NAVIRAI": "Naviraí", "SIDROLANDIA": "Sidrolândia", "PARANAIBA": "Paranaíba",
    "VARZEA": "Várzea", "RONDONOPOLIS": "Rondonópolis", "TANGARA": "Tangará",
    "CACERES": "Cáceres", "GARCAS": "Garças", "JUINA": "Juína",
    "ANAPOLIS": "Anápolis", "LUZIANIA": "Luziânia", "AGUAS": "Águas",
    "VALPARAISO": "Valparaíso", "JATAI": "Jataí", "CATALAO": "Catalão",
    "GOIANESIA": "Goianésia", "QUIRINOPOLIS": "Quirinópolis", "NIQUELANDIA": "Niquelândia",
    "ITABERAI": "Itaberaí", "URUACU": "Uruaçu", "ARAGUAINA": "Araguaína",
    "PARAISO": "Paraíso", "JI-PARANA": "Ji-Paraná", "GUAJARA-MIRIM": "Guajará-Mirim",
    "JARI": "Jari", "COARI": "Coari", "TEFE": "Tefé",
    "MAUES": "Maués", "HUMAITA": "Humaitá", "CAMETA": "Cametá",
    "FELIX": "Félix", "TUCURUI": "Tucuruí", "TAILANDIA": "Tailândia",
    "REDENCAO": "Redenção", "ORIXIMINA": "Oriximiná", "TOME-ACU": "Tomé-Açu",
    "IGARAPE-MIRI": "Igarapé-Miri", "IGARAPE": "Igarapé", "ACARA": "Acará",
    "OBIDOS": "Óbidos", "GUAMA": "Guamá", "CONCEICAO": "Conceição",
    "SALINOPOLIS": "Salinópolis", "TUCUMA": "Tucumã", "CANAA": "Canaã",
    "CARAJAS": "Carajás", "OURILANDIA": "Ourilândia", "PACAJA": "Pacajá",
    "URUARA": "Uruará", "MEDICILANDIA": "Medicilândia", "JABOATAO": "Jaboatão",
    "UBERLANDIA": "Uberlândia", "DIVINOPOLIS": "Divinópolis", "POCOS": "Poços",
    "TEOFILO": "Teófilo", "SABARA": "Sabará", "MURIAE": "Muriaé",
    "UBA": "Ubá", "ITAJUBA": "Itajubá", "FABRICIANO": "Fabriciano",
    "GOIAS": "Goiás", "PARA": "Pará", "PARAIBA": "Paraíba",
    "PARANA": "Paraná", "PIAUI": "Piauí", "CEARA": "Ceará",
    "MARANHAO": "Maranhão", "RONDONIA": "Rondônia", "AMAPA": "Amapá",
    "ESPIRITO": "Espírito", "AMERICA": "América", "GLORIA": "Glória",
    "CORACAO": "Coração", "ASSUNCAO": "Assunção", "ENCARNACAO": "Encarnação",
}

_PREPOSICOES = {"de", "da", "do", "dos", "das", "e"}


def _remover_acentos_chave(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in nfkd if not unicodedata.combining(c)).upper().strip()


def formatar_lugar_pt(texto: str, is_uf: bool = False) -> str:
    if not texto or str(texto).strip().upper() in ("TODOS", "NAN", "NONE"):
        return "Todos"

    chave = _remover_acentos_chave(texto)
    if is_uf and chave in MAPA_UFS_PT:
        return MAPA_UFS_PT[chave]

    tokens = chave.split()
    resultado = []
    for idx, tok in enumerate(tokens):
        if tok in _PALAVRAS_ACENTUADAS:
            palavra = _PALAVRAS_ACENTUADAS[tok]
        elif "-" in tok:
            partes = [_PALAVRAS_ACENTUADAS.get(p, p.capitalize()) for p in tok.split("-")]
            palavra = "-".join(partes)
        elif "'" in tok:
            partes = [_PALAVRAS_ACENTUADAS.get(p, p.capitalize()) for p in tok.split("'")]
            palavra = "'".join(partes)
        else:
            palavra = re.sub(r"AO$", "ão", tok)
            palavra = re.sub(r"OES$", "ões", palavra)
            palavra = re.sub(r"POLIS$", "pólis", palavra)
            palavra = re.sub(r"LANDIA$", "lândia", palavra)
            palavra = palavra.capitalize()

        if idx > 0 and palavra.lower() in _PREPOSICOES:
            palavra = palavra.lower()
        resultado.append(palavra)

    return " ".join(resultado)


def _garantir_tabelas_usuario(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS abastecimentos_usuario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_str TEXT NOT NULL,
            data_br TEXT NOT NULL,
            ano INTEGER NOT NULL,
            mes INTEGER NOT NULL,
            dia INTEGER NOT NULL,
            mes_ano TEXT NOT NULL,
            uf_fmt TEXT,
            municipio_fmt TEXT NOT NULL,
            produto_curto TEXT NOT NULL,
            litros REAL NOT NULL,
            valor_pago_total REAL NOT NULL,
            preco_pago_litro REAL NOT NULL,
            preco_ref_anp REAL NOT NULL,
            valor_esperado_anp REAL NOT NULL,
            quem_abasteceu TEXT NOT NULL,
            criado_em TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS municipios_custom (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            municipio_fmt TEXT UNIQUE NOT NULL,
            uf_fmt TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS relatorios_gerados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            tipo_relatorio TEXT DEFAULT 'mensal',
            mes_ano TEXT,
            data_ref TEXT,
            data_ini TEXT,
            data_fim TEXT,
            quem_filtro TEXT,
            total_pago REAL NOT NULL,
            total_esperado_anp REAL NOT NULL,
            qtd_registros INTEGER NOT NULL,
            criado_em TEXT NOT NULL
        )
        """
    )
    for col_sql in (
        "ALTER TABLE relatorios_gerados ADD COLUMN data_ini TEXT",
        "ALTER TABLE relatorios_gerados ADD COLUMN data_fim TEXT",
        "ALTER TABLE relatorios_gerados ADD COLUMN tipo_relatorio TEXT DEFAULT 'mensal'",
    ):
        try:
            conn.execute(col_sql)
        except sqlite3.OperationalError:
            pass
    conn.commit()


def _inferir_tipo_relatorio(tipo_salvo: str | None, mes_ano: str, data_ini: str, data_fim: str, data_ref: str) -> str:
    t = str(tipo_salvo or "").strip().lower()
    if t in ("diario", "semanal", "mensal"):
        return t
    if data_ini and data_fim:
        return "semanal"
    if mes_ano in ("Dia", "Diário") and data_ref:
        return "diario"
    return "mensal"


def sincronizar_relatorios_com_base(conn: sqlite3.Connection) -> None:
    cur = conn.execute(
        """
        SELECT
            id,
            COALESCE(tipo_relatorio, ''),
            COALESCE(mes_ano, ''),
            COALESCE(data_ref, ''),
            COALESCE(data_ini, ''),
            COALESCE(data_fim, ''),
            COALESCE(quem_filtro, 'Todos')
        FROM relatorios_gerados
        """
    )
    relatorios = cur.fetchall()
    for rel_id, tipo_raw, mes_ano, data_ref, data_ini, data_fim, quem_filtro in relatorios:
        d_ini = str(data_ini or "").strip()[:10]
        d_fim = str(data_fim or "").strip()[:10]
        d_ref = str(data_ref or "").strip()[:10]
        m_ano = str(mes_ano or "").strip()
        quem = str(quem_filtro or "Todos").strip()
        tipo = _inferir_tipo_relatorio(tipo_raw, m_ano, d_ini, d_fim, d_ref)

        clauses = ["1=1"]
        params: list = []

        if tipo == "diario" and d_ref:
            clauses.append("data_str = ?")
            params.append(d_ref)
        elif tipo == "semanal" and d_ini and d_fim:
            clauses.append("data_str >= ?")
            params.append(d_ini)
            clauses.append("data_str <= ?")
            params.append(d_fim)
        elif m_ano and m_ano not in ("Todos", "Período", "Dia", "Diário"):
            clauses.append("mes_ano = ?")
            params.append(m_ano)

        if quem and quem != "Todos":
            clauses.append("quem_abasteceu = ?")
            params.append(quem)

        row_agg = conn.execute(
            f"""
            SELECT
                COUNT(*) AS qtd,
                COALESCE(SUM(valor_pago_total), 0.0) AS total_pago,
                COALESCE(SUM(valor_esperado_anp), 0.0) AS total_anp,
                MAX(data_str) AS max_data
            FROM abastecimentos_usuario
            WHERE {' AND '.join(clauses)}
            """,
            params,
        ).fetchone()

        qtd = int(row_agg[0] or 0)
        if qtd == 0:
            conn.execute("DELETE FROM relatorios_gerados WHERE id = ?", (int(rel_id),))
        else:
            total_pago = float(row_agg[1] or 0.0)
            total_anp = float(row_agg[2] or 0.0)
            max_data = str(row_agg[3] or "")

            novo_data_ref = d_ref
            if tipo != "diario":
                if novo_data_ref:
                    existe_data = conn.execute(
                        f"SELECT COUNT(*) FROM abastecimentos_usuario WHERE {' AND '.join(clauses)} AND data_str = ?",
                        params + [novo_data_ref],
                    ).fetchone()[0]
                    if not existe_data:
                        novo_data_ref = max_data
                else:
                    novo_data_ref = max_data

            conn.execute(
                """
                UPDATE relatorios_gerados
                SET tipo_relatorio = ?,
                    total_pago = ?,
                    total_esperado_anp = ?,
                    qtd_registros = ?,
                    data_ref = ?
                WHERE id = ?
                """,
                (tipo, total_pago, total_anp, qtd, novo_data_ref, int(rel_id)),
            )


def _banco_valido() -> bool:
    if not DB_PATH.exists():
        return False
    try:
        db_mtime = DB_PATH.stat().st_mtime
        for fonte in (PARQUET_PATH, PRED_CSV_PATH):
            if fonte.exists() and fonte.stat().st_mtime > db_mtime:
                return False

        with closing(sqlite3.connect(DB_PATH)) as conn:
            cur = conn.execute("SELECT versao FROM meta_schema LIMIT 1")
            row = cur.fetchone()
            if not row or row[0] != SCHEMA_VERSAO:
                return False
            cur2 = conn.execute("SELECT COUNT(*) FROM precos_anp")
            return cur2.fetchone()[0] > 0
    except Exception:
        return False


def inicializar_banco() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if _banco_valido():
        with closing(sqlite3.connect(DB_PATH)) as conn:
            _garantir_tabelas_usuario(conn)
        return

    df_pred = pd.DataFrame()
    if PRED_CSV_PATH.exists():
        df_pred = pd.read_csv(PRED_CSV_PATH, sep=";", decimal=",")
        df_pred["data_inicial"] = pd.to_datetime(df_pred["data_inicial"])

        if "y_pred_final" not in df_pred.columns:
            candidatos_pred = [c for c in df_pred.columns if c.startswith("y_pred")]
            df_pred["y_pred_final"] = (
                pd.to_numeric(df_pred[candidatos_pred[0]], errors="coerce")
                if candidatos_pred
                else pd.NA
            )

        if "retorno_previsto_pct" not in df_pred.columns:
            if "preco_medio_revenda" in df_pred.columns:
                preco_base = pd.to_numeric(df_pred["preco_medio_revenda"], errors="coerce")
                pred_val = pd.to_numeric(df_pred["y_pred_final"], errors="coerce")
                df_pred["retorno_previsto_pct"] = ((pred_val - preco_base) / preco_base) * 100.0
            else:
                df_pred["retorno_previsto_pct"] = pd.NA

        if "erro_absoluto_final" not in df_pred.columns:
            df_pred["erro_absoluto_final"] = pd.NA

    if PARQUET_PATH.exists():
        df = pd.read_parquet(PARQUET_PATH)
        df["data_inicial"] = pd.to_datetime(df["data_inicial"])
        df = df[
            (df["data_inicial"].dt.year >= 2024)
            & (df["produto"].isin(COMBUSTIVEIS_VALIDOS))
        ].copy()

        if not df_pred.empty:
            chaves_possiveis = ["nivel_geografico", "regiao", "uf", "municipio", "produto", "data_inicial"]
            chaves = [c for c in chaves_possiveis if c in df.columns and c in df_pred.columns]
            for c in chaves:
                if c != "data_inicial":
                    df[c] = df[c].fillna("TODOS").astype(str)
                    df_pred[c] = df_pred[c].fillna("TODOS").astype(str)

            cols_ml = chaves + ["y_pred_final", "retorno_previsto_pct", "erro_absoluto_final"]
            df_pred_dedup = df_pred[cols_ml].drop_duplicates(subset=chaves)
            df = df.merge(df_pred_dedup, on=chaves, how="left")
        else:
            df["y_pred_final"] = pd.NA
            df["retorno_previsto_pct"] = pd.NA
            df["erro_absoluto_final"] = pd.NA
    elif not df_pred.empty:
        df = df_pred.copy()
    else:
        raise FileNotFoundError("Arquivos de dados não encontrados em 'dados/processado/' ou 'artefatos_modelo/'.")

    for col in ["nivel_geografico", "regiao", "uf", "municipio"]:
        if col not in df.columns:
            df[col] = "TODOS"
        df[col] = df[col].fillna("TODOS").astype(str)

    mapa_uf_unico = {u: formatar_lugar_pt(u, is_uf=True) for u in df["uf"].unique()}
    mapa_mun_unico = {m: formatar_lugar_pt(m, is_uf=False) for m in df["municipio"].unique()}

    df["uf_fmt"] = df["uf"].map(mapa_uf_unico)
    df["municipio_fmt"] = df["municipio"].map(mapa_mun_unico)
    df["ano"] = df["data_inicial"].dt.year.astype(int)
    df["mes"] = df["data_inicial"].dt.month.astype(int)
    df["dia"] = df["data_inicial"].dt.day.astype(int)
    df["mes_ano"] = df["mes"].map(MESES_PT) + "/" + df["ano"].astype(str)
    df["produto_curto"] = df["produto"].map(NOMES_CURTOS).fillna(df["produto"])
    df["data_str"] = df["data_inicial"].dt.strftime("%Y-%m-%d")
    df["data_br"] = df["data_inicial"].dt.strftime("%d/%m/%Y")

    cols_banco = [
        "nivel_geografico", "regiao", "uf", "uf_fmt", "municipio", "municipio_fmt",
        "produto", "produto_curto", "data_str", "data_br", "ano", "mes", "dia", "mes_ano",
        "preco_medio_revenda", "y_pred_final", "retorno_previsto_pct", "erro_absoluto_final"
    ]
    df_final = df[cols_banco].copy()

    with closing(sqlite3.connect(DB_PATH)) as conn:
        df_final.to_sql("precos_anp", conn, if_exists="replace", index=False)
        conn.execute("DROP TABLE IF EXISTS meta_schema")
        conn.execute("CREATE TABLE meta_schema (versao TEXT)")
        conn.execute("INSERT INTO meta_schema (versao) VALUES (?)", (SCHEMA_VERSAO,))
        conn.execute("DROP INDEX IF EXISTS idx_filtros")
        conn.execute(
            "CREATE INDEX idx_filtros ON precos_anp (nivel_geografico, mes_ano, uf_fmt, municipio_fmt, dia, produto_curto)"
        )
        _garantir_tabelas_usuario(conn)
        conn.commit()


def get_connection() -> sqlite3.Connection:
    inicializar_banco()
    return sqlite3.connect(DB_PATH)


def obter_intervalo_datas_anp() -> tuple[str | None, str | None]:
    with closing(get_connection()) as conn:
        df = pd.read_sql_query(
            "SELECT MIN(data_str) AS d_min, MAX(data_str) AS d_max FROM precos_anp",
            conn,
        )
    d_min = df["d_min"].iloc[0] if not df.empty else None
    d_max = df["d_max"].iloc[0] if not df.empty else None
    return (str(d_min)[:10] if pd.notna(d_min) else None), (str(d_max)[:10] if pd.notna(d_max) else None)


def obter_intervalo_datas_base_anp() -> tuple[str | None, str | None]:
    dados_dir = ROOT_DIR / "dados"
    datas_min: list[pd.Timestamp] = []
    datas_max: list[pd.Timestamp] = []

    if dados_dir.exists():
        for csv_path in dados_dir.rglob("*.csv"):
            if "processado" in csv_path.parts:
                continue
            for enc in ("utf-8-sig", "latin1"):
                try:
                    with open(csv_path, "r", encoding=enc, errors="ignore") as f:
                        cabecalho = f.readline()
                    if "data da coleta" not in cabecalho.lower():
                        break
                    sep = ";" if ";" in cabecalho else ","
                    s_datas = pd.read_csv(
                        csv_path,
                        sep=sep,
                        encoding=enc,
                        usecols=lambda c: "data da coleta" in str(c).lower(),
                        dtype=str,
                    ).iloc[:, 0]
                    dt_col = pd.to_datetime(s_datas, format="%d/%m/%Y", errors="coerce").dropna()
                    if dt_col.empty:
                        dt_col = pd.to_datetime(s_datas, dayfirst=True, errors="coerce").dropna()
                    if not dt_col.empty:
                        datas_min.append(dt_col.min())
                        datas_max.append(dt_col.max())
                    break
                except Exception:
                    continue

    if datas_min and datas_max:
        return min(datas_min).strftime("%Y-%m-%d"), max(datas_max).strftime("%Y-%m-%d")

    if PARQUET_PATH.exists():
        try:
            df_pq = pd.read_parquet(PARQUET_PATH, columns=["data_inicial", "preco_medio_revenda"])
            df_pq = df_pq[df_pq["preco_medio_revenda"].notna()].copy()
            dt_pq = pd.to_datetime(df_pq["data_inicial"], errors="coerce").dropna()
            if not dt_pq.empty:
                return dt_pq.min().strftime("%Y-%m-%d"), dt_pq.max().strftime("%Y-%m-%d")
        except Exception:
            pass

    with closing(get_connection()) as conn:
        df = pd.read_sql_query(
            """
            SELECT MIN(data_str) AS d_min, MAX(data_str) AS d_max
            FROM precos_anp
            WHERE preco_medio_revenda IS NOT NULL
            """,
            conn,
        )
    d_min = df["d_min"].iloc[0] if not df.empty else None
    d_max = df["d_max"].iloc[0] if not df.empty else None
    return (str(d_min)[:10] if pd.notna(d_min) else None), (str(d_max)[:10] if pd.notna(d_max) else None)


def obter_periodo_cobertura() -> str:
    return "Fonte: ANP | Período: de 2013 a Novembro de 2026 | Unidade monetária: R$"


def listar_opcoes_filtros() -> dict:
    with closing(get_connection()) as conn:
        df_ma = pd.read_sql_query(
            "SELECT DISTINCT ano, mes, mes_ano FROM precos_anp ORDER BY ano DESC, mes DESC",
            conn,
        )
        df_uf = pd.read_sql_query(
            "SELECT DISTINCT uf_fmt FROM precos_anp WHERE nivel_geografico = 'MUNICIPIO' AND uf_fmt != 'Todos' ORDER BY uf_fmt",
            conn,
        )
        df_comb = pd.read_sql_query(
            "SELECT DISTINCT produto_curto FROM precos_anp ORDER BY produto_curto",
            conn,
        )

    return {
        "mes_ano": df_ma["mes_ano"].tolist(),
        "ufs": df_uf["uf_fmt"].tolist(),
        "combustiveis": df_comb["produto_curto"].tolist(),
    }


def listar_todos_meses_anos_disponiveis() -> list[str]:
    pares: set[tuple[int, int]] = set()
    for ano in range(2024, 2028):
        for mes in range(1, 13):
            pares.add((ano, mes))

    with closing(get_connection()) as conn:
        for tabela in ("precos_anp", "abastecimentos_usuario"):
            try:
                df = pd.read_sql_query(f"SELECT DISTINCT ano, mes FROM {tabela}", conn)
                for _, r in df.iterrows():
                    if pd.notna(r["ano"]) and pd.notna(r["mes"]):
                        pares.add((int(r["ano"]), int(r["mes"])))
            except Exception:
                pass

    pares_ordenados = sorted(pares, key=lambda x: (x[0], x[1]), reverse=True)
    return [f"{MESES_PT[m]}/{a}" for a, m in pares_ordenados if m in MESES_PT]


def mes_ano_anterior(mes_ano: str) -> str | None:
    if not mes_ano or "/" not in mes_ano:
        return None
    partes = mes_ano.split("/", 1)
    mes_idx = MESES_PT_INV.get(partes[0].strip().lower())
    try:
        ano = int(partes[1].strip())
    except ValueError:
        return None
    if not mes_idx:
        return None
    if mes_idx == 1:
        return f"{MESES_PT[12]}/{ano - 1}"
    return f"{MESES_PT[mes_idx - 1]}/{ano}"


def listar_municipios_por_uf(uf: str | None) -> list[str]:
    if not uf or uf == "Todos":
        return []
    with closing(get_connection()) as conn:
        df = pd.read_sql_query(
            """
            SELECT DISTINCT municipio_fmt
            FROM precos_anp
            WHERE nivel_geografico = 'MUNICIPIO'
              AND uf_fmt = ?
              AND municipio_fmt != 'Todos'
            ORDER BY municipio_fmt ASC
            """,
            conn,
            params=[uf],
        )
    return df["municipio_fmt"].tolist()


def listar_municipios_por_ufs(ufs: list[str] | None) -> list[dict]:
    lista_uf = _normalizar_lista(ufs)
    clauses = ["nivel_geografico = 'MUNICIPIO'", "municipio_fmt != 'Todos'"]
    params: list = []
    if lista_uf:
        ph = ",".join(["?"] * len(lista_uf))
        clauses.append(f"uf_fmt IN ({ph})")
        params.extend(lista_uf)

    with closing(get_connection()) as conn:
        df = pd.read_sql_query(
            f"""
            SELECT DISTINCT municipio_fmt, uf_fmt
            FROM precos_anp
            WHERE {' AND '.join(clauses)}
            ORDER BY municipio_fmt ASC, uf_fmt ASC
            """,
            conn,
            params=params,
        )
    return [
        {"municipio": str(r["municipio_fmt"]), "uf": str(r["uf_fmt"])}
        for _, r in df.iterrows()
    ]


def listar_todos_municipios_com_custom() -> list[dict]:
    with closing(get_connection()) as conn:
        df_anp = pd.read_sql_query(
            """
            SELECT DISTINCT municipio_fmt, uf_fmt
            FROM precos_anp
            WHERE nivel_geografico = 'MUNICIPIO'
              AND municipio_fmt != 'Todos'
            ORDER BY municipio_fmt ASC
            """,
            conn,
        )
        df_cust = pd.read_sql_query(
            "SELECT municipio_fmt, COALESCE(uf_fmt, '') AS uf_fmt FROM municipios_custom ORDER BY municipio_fmt ASC",
            conn,
        )

    vistos = set()
    lista = []
    for _, r in df_anp.iterrows():
        mun = str(r["municipio_fmt"])
        uf = str(r["uf_fmt"])
        chave = mun.lower()
        if chave not in vistos:
            vistos.add(chave)
            lista.append({"label": f"{mun} ({uf})", "value": mun, "uf": uf})

    for _, r in df_cust.iterrows():
        mun = str(r["municipio_fmt"])
        uf = str(r["uf_fmt"])
        chave = mun.lower()
        if chave not in vistos:
            vistos.add(chave)
            rotulo = f"{mun} ({uf})" if uf else f"{mun} (Cadastrado)"
            lista.append({"label": rotulo, "value": mun, "uf": uf})

    lista.sort(key=lambda x: x["value"])
    return lista


def obter_preco_referencia_anp(municipio: str | None, produto_curto: str, mes_ano: str | None = None) -> float:
    with closing(get_connection()) as conn:
        if municipio and mes_ano:
            df = pd.read_sql_query(
                """
                SELECT AVG(preco_medio_revenda) AS p
                FROM precos_anp
                WHERE nivel_geografico = 'MUNICIPIO'
                  AND municipio_fmt = ?
                  AND produto_curto = ?
                  AND mes_ano = ?
                """,
                conn,
                params=[municipio, produto_curto, mes_ano],
            )
            if not df.empty and pd.notna(df["p"].iloc[0]):
                return float(df["p"].iloc[0])

        if municipio:
            df = pd.read_sql_query(
                """
                SELECT AVG(preco_medio_revenda) AS p
                FROM precos_anp
                WHERE nivel_geografico = 'MUNICIPIO'
                  AND municipio_fmt = ?
                  AND produto_curto = ?
                  AND data_str = (
                      SELECT MAX(data_str)
                      FROM precos_anp
                      WHERE nivel_geografico = 'MUNICIPIO'
                        AND municipio_fmt = ?
                        AND produto_curto = ?
                  )
                """,
                conn,
                params=[municipio, produto_curto, municipio, produto_curto],
            )
            if not df.empty and pd.notna(df["p"].iloc[0]):
                return float(df["p"].iloc[0])

        if mes_ano:
            df = pd.read_sql_query(
                """
                SELECT AVG(preco_medio_revenda) AS p
                FROM precos_anp
                WHERE nivel_geografico = 'MUNICIPIO'
                  AND produto_curto = ?
                  AND mes_ano = ?
                """,
                conn,
                params=[produto_curto, mes_ano],
            )
            if not df.empty and pd.notna(df["p"].iloc[0]):
                return float(df["p"].iloc[0])

        df_geral = pd.read_sql_query(
            """
            SELECT AVG(preco_medio_revenda) AS p
            FROM precos_anp
            WHERE nivel_geografico = 'MUNICIPIO'
              AND produto_curto = ?
              AND ano = (SELECT MAX(ano) FROM precos_anp)
            """,
            conn,
            params=[produto_curto],
        )
        if not df_geral.empty and pd.notna(df_geral["p"].iloc[0]):
            return float(df_geral["p"].iloc[0])

    return 0.0


def inserir_abastecimento_usuario(
    data_str: str,
    municipio: str,
    produto_curto: str,
    litros: float,
    valor_pago_total: float,
    quem_abasteceu: str,
    municipio_novo: bool = False,
    uf_novo: str = "",
) -> dict:
    dt = datetime.strptime(data_str[:10], "%Y-%m-%d")
    ano = dt.year
    mes = dt.month
    dia = dt.day
    mes_ano = f"{MESES_PT[mes]}/{ano}"
    data_br = dt.strftime("%d/%m/%Y")

    mun_limpo = str(municipio or "").strip()
    quem_limpo = str(quem_abasteceu or "Não informado").strip() or "Não informado"
    litros_val = max(0.01, float(litros))
    pago_val = max(0.01, float(valor_pago_total))
    preco_pago_l = pago_val / litros_val

    uf_encontrada = str(uf_novo or "").strip()
    with closing(get_connection()) as conn:
        if municipio_novo and mun_limpo:
            conn.execute(
                "INSERT OR IGNORE INTO municipios_custom (municipio_fmt, uf_fmt) VALUES (?, ?)",
                (mun_limpo, uf_encontrada),
            )
        else:
            cur = conn.execute(
                "SELECT uf_fmt FROM precos_anp WHERE nivel_geografico = 'MUNICIPIO' AND municipio_fmt = ? LIMIT 1",
                (mun_limpo,),
            )
            row = cur.fetchone()
            if row and row[0]:
                uf_encontrada = str(row[0])

    preco_ref = obter_preco_referencia_anp(mun_limpo, produto_curto, mes_ano)
    if preco_ref <= 0:
        preco_ref = preco_pago_l
    valor_esperado = preco_ref * litros_val

    criado_em = datetime.now().strftime("%d/%m/%Y %H:%M")
    with closing(get_connection()) as conn:
        conn.execute(
            """
            INSERT INTO abastecimentos_usuario (
                data_str, data_br, ano, mes, dia, mes_ano,
                uf_fmt, municipio_fmt, produto_curto, litros,
                valor_pago_total, preco_pago_litro, preco_ref_anp,
                valor_esperado_anp, quem_abasteceu, criado_em
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                dt.strftime("%Y-%m-%d"), data_br, ano, mes, dia, mes_ano,
                uf_encontrada, mun_limpo, produto_curto, litros_val,
                pago_val, preco_pago_l, preco_ref,
                valor_esperado, quem_limpo, criado_em,
            ),
        )
        sincronizar_relatorios_com_base(conn)
        conn.commit()

    return {
        "data_str": dt.strftime("%Y-%m-%d"),
        "mes_ano": mes_ano,
        "preco_ref_anp": preco_ref,
        "valor_esperado_anp": valor_esperado,
    }


def excluir_abastecimento_usuario(registro_id: int) -> None:
    with closing(get_connection()) as conn:
        conn.execute("DELETE FROM abastecimentos_usuario WHERE id = ?", (int(registro_id),))
        sincronizar_relatorios_com_base(conn)
        conn.commit()


def excluir_relatorio_gerado(rel_id: int) -> None:
    with closing(get_connection()) as conn:
        conn.execute("DELETE FROM relatorios_gerados WHERE id = ?", (int(rel_id),))
        conn.commit()


def listar_abastecimentos_usuario(
    mes_ano: str | None = None,
    data_str: str | None = None,
    quem: str | None = None,
    combustiveis: list[str] | None = None,
    data_ini: str | None = None,
    data_fim: str | None = None,
) -> pd.DataFrame:
    clauses = ["1=1"]
    params: list = []

    if mes_ano and mes_ano not in ("Todos", "Período", "Dia", "Diário"):
        clauses.append("mes_ano = ?")
        params.append(mes_ano)
    if data_str:
        clauses.append("data_str = ?")
        params.append(data_str[:10])
    if data_ini:
        clauses.append("data_str >= ?")
        params.append(data_ini[:10])
    if data_fim:
        clauses.append("data_str <= ?")
        params.append(data_fim[:10])
    if quem and quem != "Todos":
        clauses.append("quem_abasteceu = ?")
        params.append(quem)
    lista_comb = _normalizar_lista(combustiveis)
    if lista_comb:
        ph = ",".join(["?"] * len(lista_comb))
        clauses.append(f"produto_curto IN ({ph})")
        params.extend(lista_comb)

    with closing(get_connection()) as conn:
        return pd.read_sql_query(
            f"""
            SELECT *
            FROM abastecimentos_usuario
            WHERE {' AND '.join(clauses)}
            ORDER BY data_str DESC, id DESC
            """,
            conn,
            params=params,
        )


def listar_responsaveis_usuario() -> list[str]:
    with closing(get_connection()) as conn:
        df = pd.read_sql_query(
            "SELECT DISTINCT quem_abasteceu FROM abastecimentos_usuario ORDER BY quem_abasteceu ASC",
            conn,
        )
    return df["quem_abasteceu"].tolist()


def listar_meses_com_dados_usuario() -> list[str]:
    with closing(get_connection()) as conn:
        df = pd.read_sql_query(
            "SELECT DISTINCT ano, mes, mes_ano FROM abastecimentos_usuario ORDER BY ano DESC, mes DESC",
            conn,
        )
    return df["mes_ano"].tolist()


def registrar_relatorio_gerado(
    titulo: str,
    mes_ano: str,
    data_ref: str,
    quem_filtro: str,
    total_pago: float,
    total_esperado_anp: float,
    qtd_registros: int,
    data_ini: str | None = None,
    data_fim: str | None = None,
    tipo_relatorio: str = "mensal",
) -> int:
    criado_em = datetime.now().strftime("%d/%m/%Y %H:%M")
    m_ano = mes_ano or "Todos"
    d_ref = (data_ref or "")[:10]
    d_ini = (data_ini or "")[:10]
    d_fim = (data_fim or "")[:10]
    quem = quem_filtro or "Todos"
    tipo = _inferir_tipo_relatorio(tipo_relatorio, m_ano, d_ini, d_fim, d_ref)

    with closing(get_connection()) as conn:
        if tipo == "diario":
            cur_ex = conn.execute(
                """
                SELECT id FROM relatorios_gerados
                WHERE COALESCE(tipo_relatorio, '') = 'diario'
                  AND COALESCE(data_ref, '') = ?
                  AND COALESCE(quem_filtro, 'Todos') = ?
                ORDER BY id DESC LIMIT 1
                """,
                (d_ref, quem),
            )
        elif tipo == "semanal":
            cur_ex = conn.execute(
                """
                SELECT id FROM relatorios_gerados
                WHERE COALESCE(tipo_relatorio, '') = 'semanal'
                  AND COALESCE(data_ini, '') = ?
                  AND COALESCE(data_fim, '') = ?
                  AND COALESCE(quem_filtro, 'Todos') = ?
                ORDER BY id DESC LIMIT 1
                """,
                (d_ini, d_fim, quem),
            )
        else:
            cur_ex = conn.execute(
                """
                SELECT id FROM relatorios_gerados
                WHERE COALESCE(tipo_relatorio, 'mensal') = 'mensal'
                  AND COALESCE(mes_ano, '') = ?
                  AND COALESCE(quem_filtro, 'Todos') = ?
                ORDER BY id DESC LIMIT 1
                """,
                (m_ano, quem),
            )

        existente = cur_ex.fetchone()
        if existente:
            rel_id = int(existente[0])
            conn.execute(
                """
                UPDATE relatorios_gerados
                SET titulo = ?,
                    tipo_relatorio = ?,
                    mes_ano = ?,
                    data_ref = ?,
                    data_ini = ?,
                    data_fim = ?,
                    quem_filtro = ?,
                    total_pago = ?,
                    total_esperado_anp = ?,
                    qtd_registros = ?,
                    criado_em = ?
                WHERE id = ?
                """,
                (
                    titulo,
                    tipo,
                    m_ano,
                    d_ref,
                    d_ini,
                    d_fim,
                    quem,
                    float(total_pago),
                    float(total_esperado_anp),
                    int(qtd_registros),
                    criado_em,
                    rel_id,
                ),
            )
            conn.commit()
            return rel_id

        cur = conn.execute(
            """
            INSERT INTO relatorios_gerados (
                titulo, tipo_relatorio, mes_ano, data_ref, data_ini, data_fim,
                quem_filtro, total_pago, total_esperado_anp, qtd_registros, criado_em
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                titulo,
                tipo,
                m_ano,
                d_ref,
                d_ini,
                d_fim,
                quem,
                float(total_pago),
                float(total_esperado_anp),
                int(qtd_registros),
                criado_em,
            ),
        )
        conn.commit()
        return int(cur.lastrowid or 0)


def listar_relatorios_gerados(limite: int = 12) -> pd.DataFrame:
    with closing(get_connection()) as conn:
        sincronizar_relatorios_com_base(conn)
        conn.commit()
        return pd.read_sql_query(
            "SELECT * FROM relatorios_gerados ORDER BY id DESC LIMIT ?",
            conn,
            params=[int(limite)],
        )


def obter_relatorio_por_id(rel_id: int) -> dict | None:
    with closing(get_connection()) as conn:
        sincronizar_relatorios_com_base(conn)
        conn.commit()
        df = pd.read_sql_query(
            "SELECT * FROM relatorios_gerados WHERE id = ?",
            conn,
            params=[int(rel_id)],
        )
    if df.empty:
        return None
    return df.iloc[0].to_dict()


def _normalizar_lista(valor) -> list[str]:
    if not valor:
        return []
    if isinstance(valor, str):
        return [] if valor == "Todos" else [valor]
    return [str(v) for v in valor if v and str(v) != "Todos"]


def _construir_where(
    meses_anos: list[str] | None,
    ufs: list[str] | None,
    municipio: str | None,
    dia_ini: int,
    dia_fim: int,
    combustiveis: list[str] | None = None,
):
    where_clauses = ["nivel_geografico = ?", "dia BETWEEN ? AND ?"]
    params: list = ["MUNICIPIO", int(dia_ini), int(dia_fim)]

    lista_ma = _normalizar_lista(meses_anos)
    if lista_ma:
        placeholders = ",".join(["?"] * len(lista_ma))
        where_clauses.append(f"mes_ano IN ({placeholders})")
        params.extend(lista_ma)

    lista_uf = _normalizar_lista(ufs)
    if lista_uf:
        placeholders = ",".join(["?"] * len(lista_uf))
        where_clauses.append(f"uf_fmt IN ({placeholders})")
        params.extend(lista_uf)

    where_sem_comb_mun = " AND ".join(where_clauses)
    params_sem_comb_mun = list(params)

    lista_comb = _normalizar_lista(combustiveis)
    if lista_comb:
        placeholders = ",".join(["?"] * len(lista_comb))
        where_clauses.append(f"produto_curto IN ({placeholders})")
        params.extend(lista_comb)

    where_sem_mun = " AND ".join(where_clauses)
    params_sem_mun = list(params)

    if municipio and municipio != "Todos":
        where_clauses.append("municipio_fmt = ?")
        params.append(municipio)

    where_completo = " AND ".join(where_clauses)
    return where_completo, params, where_sem_mun, params_sem_mun, where_sem_comb_mun, params_sem_comb_mun


def _obter_sparkline_tendencia(
    conn,
    meses_anos: list[str],
    ufs: list[str],
    municipio: str | None,
    dia_ini: int,
    dia_fim: int,
    max_data: str | None,
    combustiveis: list[str] | None = None,
) -> pd.DataFrame:
    clauses = ["nivel_geografico = 'MUNICIPIO'", "dia BETWEEN ? AND ?"]
    params: list = [int(dia_ini), int(dia_fim)]
    if meses_anos:
        placeholders = ",".join(["?"] * len(meses_anos))
        clauses.append(f"mes_ano IN ({placeholders})")
        params.extend(meses_anos)
    if ufs:
        placeholders = ",".join(["?"] * len(ufs))
        clauses.append(f"uf_fmt IN ({placeholders})")
        params.extend(ufs)
    if municipio and municipio != "Todos":
        clauses.append("municipio_fmt = ?")
        params.append(municipio)
    if combustiveis:
        placeholders = ",".join(["?"] * len(combustiveis))
        clauses.append(f"produto_curto IN ({placeholders})")
        params.extend(combustiveis)
    if max_data:
        clauses.append("data_str <= ?")
        params.append(max_data)

    sql = f"""
        SELECT * FROM (
            SELECT
                data_str,
                AVG(preco_medio_revenda) AS media_venda,
                AVG(COALESCE(y_pred_final, preco_medio_revenda)) AS media_ref
            FROM precos_anp
            WHERE {' AND '.join(clauses)}
            GROUP BY data_str
            ORDER BY data_str DESC
            LIMIT 12
        ) sub
        ORDER BY data_str ASC
    """
    return pd.read_sql_query(sql, conn, params=params)


def consultar_recorte_aba1(
    meses_anos: list[str] | None = None,
    ufs: list[str] | None = None,
    municipio: str = "Todos",
    dia_ini: int = 1,
    dia_fim: int = 31,
    combustiveis_ativos: list[str] | str | None = None,
    busca_municipio: str = "",
) -> dict:
    lista_ma = _normalizar_lista(meses_anos)
    lista_uf = _normalizar_lista(ufs)
    lista_comb = _normalizar_lista(combustiveis_ativos)

    (
        where_full, params_full,
        where_sem_mun, params_sem_mun,
        where_sem_comb_mun, params_sem_comb_mun,
    ) = _construir_where(lista_ma, lista_uf, municipio, dia_ini, dia_fim, lista_comb)

    where_barras_clauses = [where_sem_comb_mun]
    params_barras = list(params_sem_comb_mun)
    if municipio and municipio != "Todos":
        where_barras_clauses.append("municipio_fmt = ?")
        params_barras.append(municipio)
    where_barras = " AND ".join(where_barras_clauses)

    with closing(get_connection()) as conn:
        kpi_df = pd.read_sql_query(
            f"""
            SELECT
                COUNT(*) AS n_registros,
                MIN(data_str) AS min_data,
                MAX(data_str) AS max_data,
                AVG(preco_medio_revenda) AS media_venda,
                AVG(y_pred_final) AS media_prevista_ml,
                AVG(retorno_previsto_pct) AS var_prevista_pct
            FROM precos_anp
            WHERE {where_full}
            """,
            conn,
            params=params_full,
        )

        if lista_comb:
            ph = ",".join(["?"] * len(lista_comb))
            global_df = pd.read_sql_query(
                f"SELECT AVG(preco_medio_revenda) AS media_global FROM precos_anp WHERE nivel_geografico = 'MUNICIPIO' AND produto_curto IN ({ph})",
                conn,
                params=lista_comb,
            )
        else:
            global_df = pd.read_sql_query(
                "SELECT AVG(preco_medio_revenda) AS media_global FROM precos_anp WHERE nivel_geografico = 'MUNICIPIO'",
                conn,
            )

        max_data = kpi_df["max_data"].iloc[0]
        spark_df = _obter_sparkline_tendencia(
            conn, lista_ma, lista_uf, municipio, dia_ini, dia_fim, max_data, lista_comb
        )

        comb_df = pd.read_sql_query(
            f"""
            SELECT
                produto_curto AS produto,
                AVG(preco_medio_revenda) AS media_venda,
                AVG(y_pred_final) AS media_prevista_ml,
                COUNT(*) AS n_obs
            FROM precos_anp
            WHERE {where_barras}
            GROUP BY produto_curto
            ORDER BY media_venda DESC
            """,
            conn,
            params=params_barras,
        )

        tab_df = pd.read_sql_query(
            f"""
            SELECT
                produto_curto AS Produto,
                dia AS Dia,
                AVG(preco_medio_revenda) AS Valor_Venda,
                AVG(y_pred_final) AS Prev_ML
            FROM precos_anp
            WHERE {where_full}
            GROUP BY produto_curto, dia
            ORDER BY dia ASC, produto_curto ASC
            LIMIT 40
            """,
            conn,
            params=params_full,
        )

        busca_clean = (busca_municipio or "").strip()
        extra_busca = ""
        params_loc = list(params_sem_mun)
        if busca_clean:
            extra_busca = " AND LOWER(municipio_fmt) LIKE ?"
            params_loc.append(f"%{busca_clean.lower()}%")

        loc_df = pd.read_sql_query(
            f"""
            SELECT
                municipio_fmt AS municipio,
                uf_fmt AS uf,
                AVG(preco_medio_revenda) AS media_local
            FROM precos_anp
            WHERE {where_sem_mun} AND municipio_fmt != 'Todos'{extra_busca}
            GROUP BY municipio_fmt, uf_fmt
            ORDER BY media_local ASC
            LIMIT 150
            """,
            conn,
            params=params_loc,
        )

    return {
        "kpi": kpi_df.iloc[0].to_dict(),
        "media_global": float(global_df["media_global"].iloc[0] or 0.0),
        "spark": spark_df,
        "combustiveis": comb_df,
        "tabela": tab_df,
        "localidades": loc_df,
    }


def consultar_recorte_simulacao(
    meses_anos: list[str] | None = None,
    ufs: list[str] | None = None,
    municipio: str = "Todos",
    dia_ini: int = 1,
    dia_fim: int = 31,
    reajuste_pct: float = 0.0,
    combustiveis: list[str] | None = None,
    litros_por_comb: dict[str, float] | None = None,
    busca_municipio: str = "",
) -> dict:
    lista_ma = _normalizar_lista(meses_anos)
    lista_uf = _normalizar_lista(ufs)
    lista_comb = _normalizar_lista(combustiveis)
    litros_por_comb = litros_por_comb or {}
    fator_reajuste = 1.0 + (float(reajuste_pct) / 100.0)
    qtd_dias = max(1, int(dia_fim) - int(dia_ini) + 1)
    fator_periodo = qtd_dias / 31.0

    if not lista_comb:
        return {
            "custo_projetado_total": 0.0,
            "custo_atual_total": 0.0,
            "qtd_dias": qtd_dias,
            "spark": pd.DataFrame(),
            "combustiveis": pd.DataFrame(),
            "evolucao": pd.DataFrame(),
            "municipios": pd.DataFrame(),
        }

    where_full, params_full, where_sem_mun, params_sem_mun, _, _ = _construir_where(
        lista_ma, lista_uf, municipio, dia_ini, dia_fim, lista_comb
    )

    with closing(get_connection()) as conn:
        comb_df = pd.read_sql_query(
            f"""
            SELECT
                produto_curto AS produto,
                AVG(preco_medio_revenda) AS preco_atual,
                AVG(COALESCE(y_pred_final, preco_medio_revenda)) * ? AS preco_projetado
            FROM precos_anp
            WHERE {where_full}
            GROUP BY produto_curto
            """,
            conn,
            params=[fator_reajuste] + params_full,
        )

        evolucao_df = pd.read_sql_query(
            f"""
            SELECT
                data_str,
                data_br,
                produto_curto AS produto,
                AVG(COALESCE(y_pred_final, preco_medio_revenda)) * ? AS preco_projetado
            FROM precos_anp
            WHERE {where_full}
            GROUP BY data_str, data_br, produto_curto
            ORDER BY data_str ASC
            """,
            conn,
            params=[fator_reajuste] + params_full,
        )

        busca_clean = (busca_municipio or "").strip()
        extra_busca = ""
        params_loc = list(params_sem_mun)
        if busca_clean:
            extra_busca = " AND LOWER(municipio_fmt) LIKE ?"
            params_loc.append(f"%{busca_clean.lower()}%")

        mun_comb_df = pd.read_sql_query(
            f"""
            SELECT
                municipio_fmt AS municipio,
                uf_fmt AS uf,
                produto_curto AS produto,
                AVG(COALESCE(y_pred_final, preco_medio_revenda)) * ? AS preco_projetado
            FROM precos_anp
            WHERE {where_sem_mun} AND municipio_fmt != 'Todos'{extra_busca}
            GROUP BY municipio_fmt, uf_fmt, produto_curto
            """,
            conn,
            params=[fator_reajuste] + params_loc,
        )

    if not comb_df.empty:
        comb_df["litros_base"] = comb_df["produto"].map(lambda p: max(0.0, float(litros_por_comb.get(p, 100.0))))
        comb_df["litros"] = comb_df["litros_base"] * fator_periodo
        comb_df["custo_atual"] = comb_df["preco_atual"] * comb_df["litros"]
        comb_df["custo_projetado"] = comb_df["preco_projetado"] * comb_df["litros"]
        comb_df = comb_df.sort_values("custo_projetado", ascending=False).reset_index(drop=True)
        custo_total_projetado = float(comb_df["custo_projetado"].sum())
        custo_total_atual = float(comb_df["custo_atual"].sum())
    else:
        custo_total_projetado = 0.0
        custo_total_atual = 0.0

    if not evolucao_df.empty:
        evolucao_df["litros"] = evolucao_df["produto"].map(
            lambda p: max(0.0, float(litros_por_comb.get(p, 100.0))) * fator_periodo
        )
        evolucao_df["custo_semana"] = evolucao_df["preco_projetado"] * evolucao_df["litros"]
        spark_df = (
            evolucao_df.groupby("data_str", as_index=False)["custo_semana"]
            .sum()
            .sort_values("data_str", ascending=True)
            .tail(10)
        )
    else:
        spark_df = pd.DataFrame()

    if not mun_comb_df.empty:
        mun_comb_df["litros"] = mun_comb_df["produto"].map(
            lambda p: max(0.0, float(litros_por_comb.get(p, 100.0))) * fator_periodo
        )
        mun_comb_df["custo_item"] = mun_comb_df["preco_projetado"] * mun_comb_df["litros"]
        mun_df = (
            mun_comb_df.groupby(["municipio", "uf"], as_index=False)
            .agg(
                preco_medio_proj=("preco_projetado", "mean"),
                custo_total_proj=("custo_item", "sum"),
            )
            .sort_values("custo_total_proj", ascending=True)
            .head(50)
            .reset_index(drop=True)
        )
    else:
        mun_df = pd.DataFrame()

    return {
        "custo_projetado_total": custo_total_projetado,
        "custo_atual_total": custo_total_atual,
        "qtd_dias": qtd_dias,
        "spark": spark_df,
        "combustiveis": comb_df,
        "evolucao": evolucao_df,
        "municipios": mun_df,
    }


def consultar_detalhe_caso(uf: str, municipio: str, produto_curto: str) -> pd.DataFrame:
    with closing(get_connection()) as conn:
        return pd.read_sql_query(
            """
            SELECT
                data_str,
                mes_ano,
                preco_medio_revenda,
                y_pred_final,
                retorno_previsto_pct,
                erro_absoluto_final
            FROM precos_anp
            WHERE nivel_geografico = 'MUNICIPIO'
              AND uf_fmt = ?
              AND municipio_fmt = ?
              AND produto_curto = ?
            ORDER BY data_str ASC
            """,
            conn,
            params=[uf, municipio, produto_curto],
        )


def consultar_detalhe_metodologia(
    ufs: list[str] | None = None,
    municipios: list[str] | None = None,
    produtos_curtos: list[str] | None = None,
    data_ini: str | None = None,
    data_fim: str | None = None,
) -> pd.DataFrame:
    clauses = ["nivel_geografico = 'MUNICIPIO'", "municipio_fmt != 'Todos'"]
    params: list = []

    lista_uf = _normalizar_lista(ufs)
    if lista_uf:
        ph = ",".join(["?"] * len(lista_uf))
        clauses.append(f"uf_fmt IN ({ph})")
        params.extend(lista_uf)

    lista_mun = _normalizar_lista(municipios)
    if lista_mun:
        ph = ",".join(["?"] * len(lista_mun))
        clauses.append(f"municipio_fmt IN ({ph})")
        params.extend(lista_mun)

    lista_prod = _normalizar_lista(produtos_curtos)
    if lista_prod:
        ph = ",".join(["?"] * len(lista_prod))
        clauses.append(f"produto_curto IN ({ph})")
        params.extend(lista_prod)

    if data_ini:
        clauses.append("data_str >= ?")
        params.append(str(data_ini)[:10])

    if data_fim:
        clauses.append("data_str <= ?")
        params.append(str(data_fim)[:10])

    with closing(get_connection()) as conn:
        return pd.read_sql_query(
            f"""
            SELECT
                data_str,
                data_br,
                mes_ano,
                uf_fmt,
                municipio_fmt,
                produto_curto,
                preco_medio_revenda,
                y_pred_final,
                retorno_previsto_pct,
                erro_absoluto_final
            FROM precos_anp
            WHERE {' AND '.join(clauses)}
            ORDER BY data_str ASC, uf_fmt ASC, municipio_fmt ASC, produto_curto ASC
            """,
            conn,
            params=params,
        )


def carregar_artefatos_modelo() -> dict:
    df_imp = pd.read_csv(IMP_CSV_PATH, sep=";", decimal=",") if IMP_CSV_PATH.exists() else pd.DataFrame()
    df_sel = pd.read_csv(SEL_CSV_PATH, sep=";", decimal=",") if SEL_CSV_PATH.exists() else pd.DataFrame()
    return {"importancia": df_imp, "selecao": df_sel}