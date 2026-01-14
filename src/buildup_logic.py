import pandas as pd


def classify(price_change, oi_change):
    if pd.isna(price_change) or pd.isna(oi_change):
        return "Neutral"
    if price_change > 0 and oi_change > 0:
        return "Long Buildup"
    if price_change < 0 and oi_change > 0:
        return "Short Buildup"
    if price_change < 0 and oi_change < 0:
        return "Long Unwinding"
    if price_change > 0 and oi_change < 0:
        return "Short Covering"
    return "Neutral"


def compute_windows(df):
    """
    TRUE Opstra logic:

    SYMBOL level output
    Active contract per day = max OPEN_INT

    1D:
      - Price Change = NET_CHANGE (bhavcopy)
      - OI Change    = % change in OPEN_INT

    5D / 21D:
      - Price Change = % change in CLOSE_PRIC
      - OI Change    = % change in OPEN_INT
    """

    rows = []

    # --------------------------------------------------
    # 1. Pick ACTIVE contract per SYMBOL per TRADE_DATE
    # --------------------------------------------------
    active = (
        df.sort_values("OPEN_INT", ascending=False)
          .groupby(["SYMBOL", "TRADE_DATE"], as_index=False)
          .first()
    )

    active = (
        active.sort_values(["SYMBOL", "TRADE_DATE"])
              .reset_index(drop=True)
    )

    # --------------------------------------------------
    # 2. Compute windows per SYMBOL
    # --------------------------------------------------
    for symbol, g in active.groupby("SYMBOL"):
        g = g.reset_index(drop=True)

        if len(g) < 2:
            continue

        latest = g.iloc[-1]
        prev = g.iloc[-2]

        # =========================
        # 1 DAY — EXACT COPY
        # =========================
        if prev.OPEN_INT > 0:
            oi_1d = (latest.OPEN_INT - prev.OPEN_INT) / prev.OPEN_INT * 100
        else:
            oi_1d = None

        rows.append({
    "Ticker": symbol,
    "EXPIRY": latest.EXPIRY,
    "Window": "1D",
    "Price Change": round(latest.NET_CHANGE, 2),
    "OI Change": round(oi_1d, 2) if oi_1d is not None else None,
    "Outlook": classify(latest.NET_CHANGE, oi_1d),
})


        # =========================
        # 5D / 21D
        # =========================
        for window in (5, 21):
            if len(g) <= window:
                continue

            past = g.iloc[-(window + 1)]

            if past.CLOSE_PRIC <= 0 or past.OPEN_INT <= 0:
                continue

            price_chg = (
                (latest.CLOSE_PRIC - past.CLOSE_PRIC)
                / past.CLOSE_PRIC * 100
            )

            oi_chg = (
                (latest.OPEN_INT - past.OPEN_INT)
                / past.OPEN_INT * 100
            )

            rows.append({
    "Ticker": symbol,
    "EXPIRY": latest.EXPIRY,
    "Window": f"{window}D",
    "Price Change": round(price_chg, 2),
    "OI Change": round(oi_chg, 2),
    "Outlook": classify(price_chg, oi_chg),
})


    return pd.DataFrame(rows)
