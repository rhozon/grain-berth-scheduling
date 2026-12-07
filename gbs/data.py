"""Data layer: ANTAQ berthings of grain ships at the Paranaguá export corridor and INMET hourly rain.

ANTAQ tables (Estatístico Aquaviário) are read from $GBS_DATA/raw/antaq, INMET station files from
$GBS_DATA/raw/inmet/<year>. ANTAQ times are local; INMET times are UTC and are moved to local time here.
"""
from __future__ import annotations

import os
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

CORRIDOR = "Corredor de Exportação Leste"
PORT = "Paranaguá"
NCM = {"1201": "soy", "1005": "corn", "2304": "meal"}
MAX_WAIT_H = 120 * 24
TZ = "America/Sao_Paulo"
DATES = {"arrival": "Data Chegada", "berthed": "Data Atracacao", "op_start": "Data Inicio Operacao",
         "op_end": "Data Termino Operacao", "unberthed": "Data Desatracacao"}


def data_dir() -> Path:
    return Path(os.environ.get("GBS_DATA", Path.home() / "data" / "berth"))


def _ascii(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()


def read_antaq(path: Path, **kw) -> pd.DataFrame:
    """Read one ANTAQ table (';' separated, ',' decimal; latin-1 before 2022, UTF-8 after) with accent-free column names."""
    for enc in ("utf-8-sig", "latin-1"):
        try:
            df = pd.read_csv(path, sep=";", encoding=enc, decimal=",", low_memory=False, **kw)
            break
        except UnicodeDecodeError:
            continue
    df.columns = [_ascii(c) for c in df.columns]
    return df


def _norm(s: pd.Series) -> pd.Series:
    return s.astype(str).map(_ascii).str.strip().str.lower()


def clean_berthings(atr: pd.DataFrame, carga: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Grain export berthings at the corridor, one row per berthing, plus counts of dropped records."""
    atr = atr[(_norm(atr["Porto Atracacao"]) == _ascii(PORT).lower()) & (_norm(atr["Terminal"]) == _ascii(CORRIDOR).lower())]
    c = carga[carga["IDAtracacao"].isin(atr["IDAtracacao"]) & (_norm(carga["Sentido"]) == "embarcados")].copy()
    c["cargo"] = c["CDMercadoria"].astype(str).str[:4].map(NCM)
    c = c.dropna(subset=["cargo"])
    by = c.groupby(["IDAtracacao", "cargo"])["VLPesoCargaBruta"].sum().reset_index()
    tons = by.groupby("IDAtracacao")["VLPesoCargaBruta"].sum()
    dom = by.sort_values("VLPesoCargaBruta").groupby("IDAtracacao").tail(1).set_index("IDAtracacao")["cargo"]
    df = atr[atr["IDAtracacao"].isin(tons.index)].copy()
    for k, col in DATES.items():
        df[k] = pd.to_datetime(df[col], format="%d/%m/%Y %H:%M:%S", errors="coerce")
    df["tons"] = df["IDAtracacao"].map(tons).astype(float)
    df["cargo"] = df["IDAtracacao"].map(dom)
    df["berth"] = df["Berco"].astype(str).str.extract(r"(\d+)", expand=False)

    log = {"missing_arrival": 0, "negative_duration": 0, "wait_over_120d": 0}
    bad = df[list(DATES)].isna().any(axis=1)
    log["missing_arrival"] = int(bad.sum())
    df = df[~bad]
    seq = [df[k] for k in DATES]
    neg = np.zeros(len(df), bool)
    for a, b in zip(seq, seq[1:]):
        neg |= (b < a).to_numpy()
    log["negative_duration"] = int(neg.sum())
    df = df[~neg]
    long = ((df["berthed"] - df["arrival"]).dt.total_seconds() / 3600 > MAX_WAIT_H).to_numpy()
    log["wait_over_120d"] = int(long.sum())
    df = df[~long]

    df = df.sort_values(["arrival", "IDAtracacao"]).reset_index(drop=True)
    df["ship_id"] = np.arange(len(df))
    df["year"] = df["unberthed"].dt.year
    return df[["ship_id", "IDAtracacao", "berth", *DATES, "cargo", "tons", "year"]], log


def load_berthings(raw_dir: Path | None = None, years=range(2018, 2025)) -> tuple[pd.DataFrame, dict[str, int]]:
    raw = (raw_dir or data_dir() / "raw") / "antaq"
    atr = pd.concat([read_antaq(raw / f"{y}Atracacao.txt") for y in years], ignore_index=True)
    cols = ["IDAtracacao", "CDMercadoria", "Sentido", "VLPesoCargaBruta"]
    carga = pd.concat([read_antaq(raw / f"{y}Carga.txt", usecols=cols) for y in years], ignore_index=True)
    return clean_berthings(atr.drop_duplicates("IDAtracacao"), carga)


def rain_stoppages(raw_dir: Path | None = None, years=range(2018, 2025), ids=None) -> pd.DataFrame:
    """Stoppages reported per berthing whose reason is rain or adverse weather: IDAtracacao, start, end."""
    raw = (raw_dir or data_dir() / "raw") / "antaq"
    p = pd.concat([read_antaq(raw / f"{y}TemposAtracacaoParalisacao.txt") for y in years], ignore_index=True)
    p = p[_norm(p["DescricaoTempoDesconto"]).str.contains("chuva")]
    if ids is not None:
        p = p[p["IDAtracacao"].isin(ids)]
    out = pd.DataFrame({"IDAtracacao": p["IDAtracacao"],
                        "start": pd.to_datetime(p["DTInicio"], format="%d/%m/%Y %H:%M:%S", errors="coerce"),
                        "end": pd.to_datetime(p["DTTermino"], format="%d/%m/%Y %H:%M:%S", errors="coerce")})
    return out.dropna().drop_duplicates().reset_index(drop=True)


def inmet_hourly(raw: pd.DataFrame) -> pd.Series:
    """INMET rows (date, hour, mm as text) to an hourly local-time series in mm; -9999 and blanks become NaN."""
    hour = raw["hour"].astype(str).str.replace(" UTC", "").str.replace(":", "").str.zfill(4).str[:2]
    ts = pd.to_datetime(raw["date"].astype(str).str.replace("/", "-") + " " + hour + ":00", utc=True)
    local = ts.dt.tz_convert(TZ).dt.tz_localize(None)
    mm = pd.to_numeric(raw["mm"].astype(str).str.replace(",", "."), errors="coerce")
    mm = mm.where(mm >= 0)
    s = pd.Series(mm.to_numpy(), index=pd.DatetimeIndex(local), name="mm")
    return s[~s.index.duplicated()].sort_index()


def read_inmet_station(raw_dir: Path, station: str, years) -> pd.Series:
    parts = []
    for y in years:
        for f in (raw_dir / "inmet" / str(y)).glob(f"*_{station}_*"):
            df = pd.read_csv(f, sep=";", skiprows=8, encoding="latin-1", dtype=str)
            df.columns = [_ascii(c).upper() for c in df.columns]
            date = next(c for c in df.columns if c.startswith("DATA"))
            hour = next(c for c in df.columns if c.startswith("HORA"))
            mm = next(c for c in df.columns if c.startswith("PRECIPITA"))
            parts.append(inmet_hourly(df.rename(columns={date: "date", hour: "hour", mm: "mm"})[["date", "hour", "mm"]]))
    s = pd.concat(parts).sort_index()
    return s[~s.index.duplicated()]


def fill_rain(primary: pd.Series, backup: pd.Series, clim: pd.Series) -> pd.DataFrame:
    """Fill gaps of the primary station from the backup, then from climatology; never read a gap as dry."""
    b = backup.reindex(primary.index)
    c = clim.reindex(primary.index)
    mm = primary.fillna(b).fillna(c)
    return pd.DataFrame({"mm": mm, "filled": primary.isna().to_numpy()}, index=primary.index)


def load_rain(raw_dir: Path | None = None, station: str = "A873", backup: str = "A851", years=range(2018, 2025)) -> pd.DataFrame:
    raw = raw_dir or data_dir() / "raw"
    p = read_inmet_station(raw, station, years)
    idx = pd.date_range(f"{min(years)}-01-01", f"{max(years)}-12-31 23:00", freq="h")
    p = p.reindex(idx)
    b = read_inmet_station(raw, backup, years)
    return fill_rain(p, b, climatology(idx, p))


def climatology(idx: pd.DatetimeIndex, s: pd.Series, fit_years=range(2018, 2022), seed: int = 0) -> pd.Series:
    """For each hour of idx, a rain value drawn from the observed hours of s in the same (month, hour of day),
    fit years only, with a fixed seed. A draw keeps the share of wet hours; a mean would turn many gap hours
    into rain hours."""
    d = s.dropna()
    d = d[d.index.year.isin(list(fit_years))]
    pools = {k: g.to_numpy() for k, g in d.groupby([d.index.month, d.index.hour])}
    rng = np.random.default_rng(seed)
    out = np.full(len(idx), np.nan)
    for i, (m, h) in enumerate(zip(idx.month, idx.hour)):
        pool = pools.get((m, h))
        if pool is not None:
            out[i] = pool[rng.integers(len(pool))]
    return pd.Series(out, index=idx)
