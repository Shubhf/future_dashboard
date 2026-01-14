import pandas as pd
from pathlib import Path
from datetime import datetime
import re


def extract_trade_date(filename: str):
    m = re.search(r'fo(\d{6})', filename.lower())
    return datetime.strptime(m.group(1), "%d%m%y") if m else None


def extract_symbol(contract: str):
    m = re.match(r'FUT(?:STK|IDX)([A-Z0-9]+)', contract)
    return m.group(1) if m else None


def extract_expiry(contract: str):
    m = re.search(r'(\d{2}-[A-Z]{3}-\d{4})', contract)
    return datetime.strptime(m.group(1), "%d-%b-%Y") if m else None


def load_symbol_timeseries(processed_dir: Path) -> pd.DataFrame:
    rows = []

    files = sorted(processed_dir.glob("fo*.csv"))
    if not files:
        return pd.DataFrame()

    for file in files:
        trade_date = extract_trade_date(file.name)
        if trade_date is None:
            continue

        df = pd.read_csv(file)
        df.columns = df.columns.str.strip().str.upper()

        required = {
            "CONTRACT_D",
            "PREVIOUS_S",
            "CLOSE_PRIC",
            "NET_CHANGE",
            "OI_NO_CON",
        }
        if not required.issubset(df.columns):
            continue

        df["SYMBOL"] = df["CONTRACT_D"].apply(extract_symbol)
        df["EXPIRY"] = df["CONTRACT_D"].apply(extract_expiry)
        df["TRADE_DATE"] = trade_date

        df["OPEN_INT"] = pd.to_numeric(df["OI_NO_CON"], errors="coerce")
        df["CLOSE_PRIC"] = pd.to_numeric(df["CLOSE_PRIC"], errors="coerce")
        df["PREVIOUS_S"] = pd.to_numeric(df["PREVIOUS_S"], errors="coerce")
        df["NET_CHANGE"] = pd.to_numeric(df["NET_CHANGE"], errors="coerce")

        df = df.dropna(
            subset=[
                "SYMBOL",
                "EXPIRY",
                "OPEN_INT",
                "CLOSE_PRIC",
                "PREVIOUS_S",
                "NET_CHANGE",
            ]
        )

        if df.empty:
            continue

        # --------------------------------------------------
        # ACTIVE CONTRACT (Opstra logic)
        # Nearest non-expired expiry, NOT max OI
        # --------------------------------------------------
        df = df[df["EXPIRY"] >= trade_date]
        if df.empty:
            continue

        active = (
            df.sort_values("EXPIRY")
              .groupby("SYMBOL", as_index=False)
              .first()
        )

        rows.append(
            active[
                [
                    "SYMBOL",
                    "EXPIRY",
                    "TRADE_DATE",
                    "CLOSE_PRIC",
                    "PREVIOUS_S",
                    "NET_CHANGE",
                    "OPEN_INT",
                ]
            ]
        )

    if not rows:
        return pd.DataFrame()

    return (
        pd.concat(rows, ignore_index=True)
          .sort_values(["SYMBOL", "TRADE_DATE"])
          .reset_index(drop=True)
    )
