"""Olist dashboard: reads the CSV files that main.py saves in output/."""

from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

# Paths relative to this file, not to the folder streamlit is launched from.
# We don't import them from src/: streamlit only adds dashboard/ to sys.path,
# and the dashboard should not depend on MySQL or the .env file.
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"

# Dataset name -> columns to parse as dates (the other types pandas infers correctly)
DATASETS = {
    "clientes_actividad": [],
    "vendedores": [],
    "catalogo_productos": [],
    "entregas_retrasos": [
        "order_purchase_timestamp",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
}


@st.cache_data
def load_csv(name: str, modified: float) -> pd.DataFrame:
    """Read output/<name>.csv.

    `modified` is the file's modification time. It is not used inside the function:
    it only changes the cache key, so re-running main.py loads the new data.
    """
    df = pd.read_csv(OUTPUT_DIR / f"{name}.csv", parse_dates=DATASETS[name])
    if name == "entregas_retrasos":
        # 0.0 / 1.0 / NaN -> False / True / <NA>.
        # "boolean" (not bool) keeps the NaN as <NA>; bool would turn them into True.
        # .mean() skips <NA>, so it gives the % of late deliveries over delivered orders.
        df["con_retraso"] = df["con_retraso"].astype("boolean")
    return df


def load_all() -> dict[str, pd.DataFrame]:
    """Load every dataset. Stop the app with a clear message if a CSV is missing."""
    missing = [name for name in DATASETS if not (OUTPUT_DIR / f"{name}.csv").exists()]
    if missing:
        st.error(f"Missing CSV files in output/: {', '.join(missing)}. "
                 "Run `python main.py` first.")
        st.stop()  # nothing below this line runs
    return {
        name: load_csv(name, (OUTPUT_DIR / f"{name}.csv").stat().st_mtime)
        for name in DATASETS
    }


# --- Page ---

# Must be the first st. call in the script
st.set_page_config(page_title="Olist dashboard", page_icon="📦", layout="wide")
st.title("📦 Olist dashboard")

data = load_all()

# Shows when the ETL last ran: proves the dashboard picks up new data
last_run = datetime.fromtimestamp((OUTPUT_DIR / "entregas_retrasos.csv").stat().st_mtime)
st.caption(f"Data from the last ETL run: {last_run:%d/%m/%Y %H:%M}")
