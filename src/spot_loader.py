import pandas as pd
from pathlib import Path
from datetime import datetime
import re


def extract_trade_date(filename: str):
    m = re.search(r'cm(\d{6})', filename.lower())
    return datetime.strptime(m.group(1), "%d%m%y") if m else None


def load_spot_timeseries(processed_dir: Path) -> pd.DataFrame:
    rows = []

    files = sorted(processed_dir.glob("cm*.csv"))
    if not files:
        return pd.DataFrame()

    for file in files:
        trade_date = extract_trade_date(file.name)
        if trade_date is None:
            continue

        df = pd.read_csv(file)
        df.columns = df.columns.str.strip().str.upper()

        required = {"SYMBOL", "CLOSE"}
        if not required.issubset(df.columns):
            continue

        df["SPOT_CLOSE"] = pd.to_numeric(df["CLOSE"], errors="coerce")
        df["TRADE_DATE"] = trade_date

        df = df.dropna(subset=["SYMBOL", "SPOT_CLOSE"])

        rows.append(df[["SYMBOL", "TRADE_DATE", "SPOT_CLOSE"]])

    if not rows:
        return pd.DataFrame()

    return (
        pd.concat(rows, ignore_index=True)
          .sort_values(["SYMBOL", "TRADE_DATE"])
          .reset_index(drop=True)
    )
