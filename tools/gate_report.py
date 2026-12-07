"""Print the numbers behind docs/data-gate.md: corridor berthings, port-wide grain exports by year, drop log, rain coverage."""
import pandas as pd

from gbs import data

YEARS = range(2018, 2025)
raw = data.data_dir() / "raw"
df, log = data.load_berthings(raw, YEARS)
print("drop log", log)
print(df.groupby("year").agg(ships=("ship_id", "size"), kt=("tons", lambda x: round(x.sum() / 1e3))).to_string())
print(df.groupby(["year", "berth"]).size().unstack(fill_value=0).to_string())
print((df.groupby(["year", "cargo"]).tons.sum() / 1e6).round(2).unstack().to_string())
w = (df.berthed - df.arrival).dt.total_seconds() / 86400
print("wait days mean/p50/p90 by year"); print(w.groupby(df.year).describe(percentiles=[.5, .9])[["mean", "50%", "90%", "max"]].round(1).to_string())

port = []
for y in YEARS:
    a = data.read_antaq(raw / "antaq" / f"{y}Atracacao.txt", usecols=lambda c: True)
    a = a[a["Porto Atracacao"].astype(str).str.contains("Paranagu")]
    c = data.read_antaq(raw / "antaq" / f"{y}Carga.txt", usecols=["IDAtracacao", "CDMercadoria", "Sentido", "VLPesoCargaBruta"])
    c = c[c.IDAtracacao.isin(a.IDAtracacao) & c.Sentido.astype(str).str.startswith("Embarc")]
    c["cargo"] = c.CDMercadoria.astype(str).str[:4].map(data.NCM)
    port.append((c.groupby("cargo").VLPesoCargaBruta.sum() / 1e6).rename(y))
print("Paranagua port-wide grain exports (Mt)"); print(pd.concat(port, axis=1).round(3).to_string())

r = data.load_rain(raw, "A873", "A851", YEARS)
print("rain hours", len(r), "filled share", round(r.filled.mean(), 3))
print(r.filled.groupby(r.index.year).mean().round(3).to_string())
