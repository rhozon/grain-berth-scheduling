import numpy as np
import pandas as pd

from gbs import data


def _atr(rows):
    cols = ["IDAtracacao", "Berco", "Porto Atracacao", "Terminal", "Data Chegada", "Data Atracacao",
            "Data Inicio Operacao", "Data Termino Operacao", "Data Desatracacao"]
    return pd.DataFrame(rows, columns=cols)


def _carga(rows):
    return pd.DataFrame(rows, columns=["IDAtracacao", "CDMercadoria", "Sentido", "VLPesoCargaBruta"])


GOOD = [1, "Berço 212", "Paranaguá", "Corredor de Exportação Leste", "01/03/2022 10:00:00",
        "05/03/2022 10:00:00", "05/03/2022 12:00:00", "07/03/2022 12:00:00", "07/03/2022 14:00:00"]


def test_drops_bad_records_and_counts_them():
    no_arrival = [2] + GOOD[1:4] + [None] + GOOD[5:]
    negative = [3] + GOOD[1:6] + ["07/03/2022 12:00:00", "05/03/2022 12:00:00", "07/03/2022 14:00:00"]
    too_long = [4] + GOOD[1:4] + ["01/01/2022 10:00:00"] + ["15/05/2022 10:00:00"] + GOOD[6:]
    too_long[6:9] = ["15/05/2022 12:00:00", "17/05/2022 12:00:00", "17/05/2022 14:00:00"]
    atr = _atr([GOOD, no_arrival, negative, too_long])
    carga = _carga([[i, "1201", "Embarcados", 60000.0] for i in (1, 2, 3, 4)])
    df, log = data.clean_berthings(atr, carga)
    assert list(df["ship_id"]) == [0]
    assert log == {"missing_arrival": 1, "negative_duration": 1, "wait_over_120d": 1}


def test_corridor_filter_keeps_only_grain():
    other_berth = [5, "Berço 206", "Paranaguá", "Cais Público"] + GOOD[4:]
    fert = [6] + GOOD[1:]
    atr = _atr([GOOD, other_berth, fert])
    carga = _carga([[1, "1201", "Embarcados", 60000.0], [5, "1005", "Embarcados", 50000.0],
                    [6, "3105", "Desembarcados", 40000.0]])
    df, _ = data.clean_berthings(atr, carga)
    assert len(df) == 1
    assert df.iloc[0]["cargo"] == "soy" and df.iloc[0]["tons"] == 60000.0
    assert df.iloc[0]["berth"] == "212"


def test_dominant_cargo_by_tons():
    atr = _atr([GOOD])
    carga = _carga([[1, "1201", "Embarcados", 20000.0], [1, "2304", "Embarcados", 40000.0]])
    df, _ = data.clean_berthings(atr, carga)
    assert df.iloc[0]["cargo"] == "meal" and df.iloc[0]["tons"] == 60000.0


def test_rain_shifted_from_utc():
    raw = pd.DataFrame({"date": ["2020/01/15"], "hour": ["1500 UTC"], "mm": ["1,2"]})
    s = data.inmet_hourly(raw)
    assert s.index[0] == pd.Timestamp("2020-01-15 12:00")
    assert s.iloc[0] == 1.2


def test_rain_gap_filled_and_flagged():
    idx = pd.date_range("2020-01-01", periods=6, freq="h")
    primary = pd.Series([0.0, np.nan, np.nan, np.nan, 0.0, 0.0], index=idx)
    backup = pd.Series([0.0, 2.0, 1.0, np.nan, 0.0, 0.0], index=idx)
    clim = pd.Series(0.3, index=idx)
    out = data.fill_rain(primary, backup, clim)
    assert list(out["mm"]) == [0.0, 2.0, 1.0, 0.3, 0.0, 0.0]
    assert list(out["filled"]) == [False, True, True, True, False, False]


def test_climatology_draw_keeps_wet_share_and_uses_fit_years_only():
    fit = pd.date_range("2020-01-01", "2020-01-31 23:00", freq="h")
    test = pd.date_range("2022-01-01", "2022-01-31 23:00", freq="h")
    rng = np.random.default_rng(1)
    fit_mm = np.where(rng.random(len(fit)) < 0.25, 5.0, 0.0)
    s = pd.concat([pd.Series(fit_mm, index=fit), pd.Series(10.0, index=test)])
    idx = pd.date_range("2021-01-01", "2021-01-31 23:00", freq="h")
    c = data.climatology(idx, s, fit_years=range(2018, 2022), seed=0)
    assert c.notna().all()
    assert set(np.unique(c)) <= {0.0, 5.0}
    assert abs((c >= 0.2).mean() - 0.25) < 0.05
