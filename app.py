import streamlit as st
from pathlib import Path
import pandas as pd

from src.loader import load_symbol_timeseries
from src.buildup_logic import compute_windows


# ---------------- Page Config ----------------
st.set_page_config(
    page_title="Futures Buildup Screener",
    page_icon="📊",
    layout="wide"
)

# ---------------- Global Styling ----------------
st.markdown("""
<style>

/* App container */
.block-container {
    max-width: 1200px;
    margin: auto;
    padding-top: 1.2rem;
    padding-bottom: 3rem;
}

/* Headings */
h1 {
    text-align: center;
    font-weight: 600;
    margin-bottom: 0.8rem !important;
}
h2, h3 {
    text-align: left;
    font-weight: 600;
}

/* Card */
.card {
    background-color: #ffffff;
    border-radius: 14px;
    padding: 1.4rem 1.6rem;
    box-shadow: 0 6px 18px rgba(0,0,0,0.06);
    margin-bottom: 1.6rem;
}

/* Dataframe alignment */
div[data-testid="stDataFrame"] table th,
div[data-testid="stDataFrame"] table td {
    text-align: center !important;
    vertical-align: middle !important;
    padding: 6px 8px !important;
}

/* Header row */
thead tr th {
    background-color: #F9FAFB !important;
    font-size: 12px !important;
}

/* Dataframe container */
div[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
}

/* Font size */
.stDataFrame {
    font-size: 13px;
}

</style>
""", unsafe_allow_html=True)

# ---------------- Header ----------------
st.markdown("<h1>📊 Futures Buildup Screener</h1>", unsafe_allow_html=True)

processed_dir = Path("data/processed")

# ---------------- Load Data ----------------
df = load_symbol_timeseries(processed_dir)
if df.empty:
    st.error("No data found. Please check bhavcopy files.")
    st.stop()

# ---------------- Compute Buildup ----------------
summary = compute_windows(df)
if summary.empty:
    st.error("Not enough data to compute buildup.")
    st.stop()

# ---------------- Expiry Handling ----------------
summary["EXPIRY"] = pd.to_datetime(summary["EXPIRY"])

latest_trade_date = df["TRADE_DATE"].max()
current_expiry = summary.loc[
    summary["EXPIRY"] >= latest_trade_date, "EXPIRY"
].min()

expiry_dates = sorted(summary["EXPIRY"].dropna().unique())

expiry_options = {
    exp.strftime("%d %b %Y"): exp
    for exp in expiry_dates
}

default_expiry_label = next(
    label for label, exp in expiry_options.items()
    if exp == current_expiry
)

# ---------------- Helpers ----------------
def format_change(val):
    if pd.isna(val):
        return ""
    return f"{val:+.2f}"


def number_style(val):
    try:
        num = float(val)
    except:
        return ""
    if num > 0:
        return "color:#1F7A5A;font-weight:500"
    if num < 0:
        return "color:#B23B3B;font-weight:500"
    return ""


def outlook_style(val):
    base = "font-weight:600;border-radius:999px;padding:2px 10px;"
    if val == "Long Buildup":
        return base + "background-color:#1F7A5A;color:white;"
    if val == "Short Buildup":
        return base + "background-color:#B23B3B;color:white;"
    if val == "Short Covering":
        return base + "background-color:#E6B800;color:#2D2A00;"
    if val == "Long Unwinding":
        return base + "background-color:#E67E22;color:white;"
    return ""

# ---------------- Filters Card ----------------
st.markdown("<div class='card'>", unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns([2, 2, 3, 3])

with c1:
    window = st.selectbox("Timeframe", ["1D", "5D", "21D"])

with c2:
    sort_by = st.selectbox("Sort by", ["OI Change", "Price Change"])

with c3:
    expiry_label = st.selectbox(
        "Expiry",
        list(expiry_options.keys()),
        index=list(expiry_options.keys()).index(default_expiry_label)
    )

with c4:
    search = st.text_input("Search ticker")

st.markdown("</div>", unsafe_allow_html=True)

expiry_choice = expiry_options[expiry_label]

# ---------------- Filter Data ----------------
view = summary[
    (summary["Window"] == window) &
    (summary["EXPIRY"] == expiry_choice)
].copy()

if search:
    view = view[view["Ticker"].str.contains(search.upper(), na=False)]

sort_col = "OI Change" if sort_by == "OI Change" else "Price Change"
view = view.sort_values(sort_col, ascending=False)

# ---------------- Formatting ----------------
view["Price Change %"] = view["Price Change"].apply(format_change)
view["OI Change %"] = view["OI Change"].apply(format_change)

display_cols = [
    "Ticker",
    "Price Change %",
    "OI Change %",
    "Outlook",
]

# ---------------- Table Card ----------------
st.markdown("<div class='card'>", unsafe_allow_html=True)

st.markdown(
    f"<h3 style='margin-top:0'>Futures Buildup · {window} · {expiry_label}</h3>",
    unsafe_allow_html=True
)

st.dataframe(
    view[display_cols]
        .style
        .applymap(number_style, subset=["Price Change %", "OI Change %"])
        .applymap(outlook_style, subset=["Outlook"]),
    use_container_width=True,
    height=600,
    hide_index=True
)

st.markdown("</div>", unsafe_allow_html=True)

# ---------------- Footer ----------------
st.caption(
    "Methodology: Futures buildup is computed using price change and "
    "open interest change from NSE FO bhavcopy on a per-expiry basis."
)
