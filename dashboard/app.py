"""Olist dashboard: reads the CSV files that main.py saves in output/."""

from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import json
import subprocess
import sys

# One colour for every Plotly Express chart (same teal as the theme in .streamlit/config.toml)
ACCENT = "#0F766E"
px.defaults.color_discrete_sequence = [ACCENT]

# Paths relative to this file, not to the folder streamlit is launched from.
# We don't import them from src/: streamlit only adds dashboard/ to sys.path,
# and the dashboard should not depend on MySQL or the .env file.
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
GEOJSON_PATH = Path(__file__).resolve().parent / "assets" / "brazil-states.geojson"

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


def show_etl_button() -> None:
    """Sidebar button that re-runs the ETL (main.py) so the dashboard shows fresh data."""
    st.sidebar.header("Data")
    clicked = st.sidebar.button(
        "🔄 Re-run ETL",
        help="Runs python main.py: reads MySQL and rewrites the CSV files in output/.",
    )
    if not clicked:
        return  # nothing to do on normal reruns (filters, radios...)

    with st.sidebar:
        with st.spinner("Running ETL..."):
            # Run main.py in a separate process instead of importing src/:
            # the dashboard keeps working without MySQL or .env, main.py handles that.
            # sys.executable = the same Python running streamlit (your venv).
            result = subprocess.run(
                [sys.executable, str(BASE_DIR / "main.py")],
                cwd=BASE_DIR,         # run from the project root, like in the README
                capture_output=True,  # keep stdout/stderr to show them here
                text=True,            # get str instead of bytes
            )

    # main.py returns 0 if everything went well, 1 if something failed
    if result.returncode == 0:
        st.sidebar.success("ETL finished. Data updated.")
    else:
        # main.py prints its errors to stderr, starting with "ERROR:"
        st.sidebar.error(result.stderr or "The ETL failed without an error message.")


def show_sidebar(orders: pd.DataFrame) -> tuple[list, list]:
    """Show the year and state filters in the sidebar. Return what the user selected."""
    st.sidebar.header("Filters")

    # Options come from entregas_retrasos: it has every year and every customer state
    years = st.sidebar.multiselect(
        "Year",
        sorted(orders["anio"].unique().tolist()),
        placeholder="All years",
    )
    states = st.sidebar.multiselect(
        "State",
        sorted(orders["customer_state"].unique().tolist()),
        format_func=lambda code: f"{code} · {STATE_NAMES.get(code, code)}",
        placeholder="All states",
    )

    st.sidebar.caption(
        "Leave a filter empty to see everything. "
        "State is the customer's state, except in the sellers chart "
        "(seller's state). Categories are filtered by year only. "
        "Customers are filtered by the year of their first order."
    )
    return years, states


def filter_data(data: dict[str, pd.DataFrame], years: list, states: list) -> dict[str, pd.DataFrame]:
    """Apply the sidebar filters to every dataset. An empty selection means 'all'."""
    filtered = {}
    for name, df in data.items():
        year_col, state_col = FILTER_COLUMNS[name]

        # Start with every row selected and remove the ones that don't match
        mask = pd.Series(True, index=df.index)
        if years:
            mask &= df[year_col].isin(years)
        if states and state_col:  # catalogo_productos has no state column
            mask &= df[state_col].isin(states)

        filtered[name] = df[mask]
    return filtered


# Orders that do not count in the KPIs (README -> KPIs)
EXCLUDED_STATUSES = ("canceled", "unavailable")

# Dataset -> (year column, state column). None = the dataset can't be filtered by state.
# README -> Grain -> Filters
FILTER_COLUMNS = {
    "entregas_retrasos": ("anio", "customer_state"),
    "clientes_actividad": ("anio_primer_pedido", "customer_state"),
    "vendedores": ("anio", "seller_state"),
    "catalogo_productos": ("anio", None),
}

# Brazilian state codes -> full names, shown when hovering the geography chart
STATE_NAMES = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas",
    "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo",
    "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul",
    "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
    "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina",
    "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins",
}


def format_brl(value: float) -> str:
    """Short currency format so the value fits in a metric: R$ 15.74M, R$ 51.8K, R$ 160.26."""
    if value >= 1_000_000:
        return f"R$ {value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"R$ {value / 1_000:.1f}K"
    return f"R$ {value:,.2f}"


def compute_kpis(orders: pd.DataFrame) -> dict:
    """Compute the 4 README KPIs from entregas_retrasos (one row per order).

    Excludes canceled and unavailable orders here, so callers can't forget it.
    Returns None for ratios that can't be computed (e.g. a filter with no orders).
    """
    valid = orders[~orders["order_status"].isin(EXCLUDED_STATUSES)]

    revenue = valid["payment_value"].sum()
    num_orders = len(valid)  # grain is validated: one row per order_id
    # con_retraso is <NA> for orders not delivered, and .mean() skips them,
    # so the denominator is delivered orders, as defined in the README
    late_rate = valid["con_retraso"].mean()

    return {
        "revenue": revenue,
        "num_orders": num_orders,
        "avg_ticket": revenue / num_orders if num_orders else None,
        "late_rate": None if pd.isna(late_rate) else late_rate,
    }


def show_kpis(kpis: dict) -> None:
    """Show the KPIs in a row of 4 st.metric."""
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Revenue",
        format_brl(kpis["revenue"]),
        help=("Sum of payment_value (what the customer pays, shipping included). "
              f"Exact: R$ {kpis['revenue']:,.2f}"),
        border=True,
    )
    col2.metric(
        "Orders",
        f"{kpis['num_orders']:,}",
        help="Number of orders.",
        border=True,
    )
    col3.metric(
        "Average ticket",
        "–" if kpis["avg_ticket"] is None else f"R$ {kpis['avg_ticket']:,.2f}",
        help="Revenue / number of orders.",
        border=True,
    )
    col4.metric(
        "Late deliveries",
        "–" if kpis["late_rate"] is None else f"{kpis['late_rate']:.2%}",
        help="Orders delivered after the estimated date / delivered orders.",
        border=True,
    )


def show_customer_chart(customers: pd.DataFrame) -> None:
    """Bar chart: how many customers placed 1, 2, 3 or 4+ orders (clientes_actividad)."""
    # Group 4 or more orders in one bar, so a few heavy buyers don't stretch the chart
    orders_group = customers["num_pedidos"].clip(upper=4).astype(str).replace("4", "4+")

    # Count customers per group -> table with columns: orders | customers
    counts = (
        orders_group.value_counts()
        .sort_index()
        .rename_axis("orders")
        .reset_index(name="customers")
    )

    # % of customers in each group, shown on top of the bars
    counts["share"] = counts["customers"] / counts["customers"].sum()

    fig = px.bar(
        counts,
        x="orders",
        y="customers",
        text=counts["share"].map("{:.1%}".format),
        labels={"orders": "Orders per customer", "customers": "Customers"},
        title="How many times do customers buy?",
    )
    fig.update_traces(textposition="outside")
    fig.update_xaxes(type="category")
    st.plotly_chart(fig)


def show_geography_chart(orders: pd.DataFrame) -> None:
    """Horizontal bar chart: top 10 states or cities by revenue (entregas_retrasos)."""
    # Same rule as the KPIs: canceled and unavailable orders don't count
    valid = orders[~orders["order_status"].isin(EXCLUDED_STATUSES)]

    # Reserve the chart's spot first, so it is drawn ABOVE the radio
    # (Streamlit draws elements in the order they are called)
    chart_slot = st.empty()

    # Let the user choose the level of detail
    level = st.radio("Group revenue by", ["States", "Cities"], horizontal=True)

    if level == "States":
        revenue = valid.groupby("customer_state", as_index=False)["payment_value"].sum()
        revenue["place"] = revenue["customer_state"]
    else:
        # Group by city AND state, some city names exist in more than one state
        revenue = valid.groupby(["customer_city", "customer_state"], as_index=False)["payment_value"].sum()
        revenue["place"] = revenue["customer_city"].str.title() + " (" + revenue["customer_state"] + ")"

    # Full state names for the tooltip
    revenue["state_name"] = revenue["customer_state"].map(STATE_NAMES)

    # Keep only the 10 places with the most revenue
    top = revenue.nlargest(10, "payment_value")

    fig = px.bar(
        top,
        hover_name="place",
        hover_data={"state_name": True, "payment_value": ":,.2f", "place": False},
        x="payment_value",
        y="place",
        orientation="h",
        text=top["payment_value"].map(format_brl),
        labels={"payment_value": "Revenue (R$)", "place": "", "state_name": "State"},
        title=f"Top 10 {level.lower()} by revenue",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_yaxes(autorange="reversed")
    chart_slot.plotly_chart(fig)  # fill the reserved spot


def show_time_chart(orders: pd.DataFrame) -> None:
    """Line chart: monthly orders, revenue or delivery time (entregas_retrasos)."""
    # Same rule as the KPIs: canceled and unavailable orders don't count
    valid = orders[~orders["order_status"].isin(EXCLUDED_STATUSES)].copy()

    # Purchase month: 2017-03-14 -> 2017-03-01 (x-axis)
    valid["month"] = valid["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()

    # Days from purchase to delivery (NaN if the order was not delivered)
    valid["delivery_days"] = (valid["order_delivered_customer_date"] - valid["order_purchase_timestamp"]).dt.days

    # One row per month with the 3 metrics
    monthly = valid.groupby("month", as_index=False).agg(
        orders=("order_id", "count"),
        revenue=("payment_value", "sum"),
        delivery_days=("delivery_days", "mean"),
    )

    # Option shown to the user -> column in `monthly`
    metrics = {
        "Orders": "orders",
        "Revenue (R$)": "revenue",
        "Average delivery time (days)": "delivery_days",
    }
    # Reserve the chart's spot first, so it is drawn ABOVE the radio
    # (Streamlit draws elements in the order they are called)
    chart_slot = st.empty()
    choice = st.radio("Metric", list(metrics), horizontal=True)
    column = metrics[choice]

    fig = px.line(
        monthly,
        x="month",
        y=column,
        markers=True,
        labels={"month": "", column: choice},
        title=f"{choice} per month",
    )
    chart_slot.plotly_chart(fig)  # fill the reserved spot
    st.caption("The first months (2016) and the last one have very few orders: "
               "the dataset starts and ends there, it's not a real drop.")


def show_sellers_categories_chart(sellers: pd.DataFrame, categories: pd.DataFrame) -> None:
    """Horizontal bar chart: top 10 sellers or product categories by sales
    (vendedores / catalogo_productos)."""
    # Both CSVs already exclude canceled and unavailable orders (see the SQL queries)

    # Reserve the chart's spot first, so it is drawn ABOVE the radio
    # (Streamlit draws elements in the order they are called)
    chart_slot = st.empty()
    view = st.radio("Show", ["Sellers", "Categories"], horizontal=True)

    if view == "Sellers":
        # The CSV has one row per seller per year -> add up the years
        totals = sellers.groupby(
            ["seller_id", "seller_city", "seller_state"], as_index=False
        )[["ventas", "num_pedidos"]].sum()
        # seller_id is a 32-char hash: first 8 chars + where the seller is
        totals["name"] = (
                totals["seller_id"].str[:8] + " · "
                + totals["seller_city"].str.title() + " (" + totals["seller_state"] + ")"
        )
    else:
        # One row per category per year -> add up the years
        totals = categories.groupby("categoria_en", as_index=False)[["ventas", "num_pedidos"]].sum()
        # health_beauty -> Health beauty
        totals["name"] = totals["categoria_en"].str.replace("_", " ").str.capitalize()

    top = totals.nlargest(10, "ventas")

    fig = px.bar(
        top,
        x="ventas",
        y="name",
        orientation="h",
        text=top["ventas"].map(format_brl),
        hover_name="name",
        hover_data={"ventas": ":,.2f", "num_pedidos": ":,", "name": False},
        labels={"ventas": "Sales (R$)", "name": "", "num_pedidos": "Orders"},
        title=f"Top 10 {view.lower()} by sales",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_yaxes(autorange="reversed")
    chart_slot.plotly_chart(fig)  # fill the reserved spot
    st.caption("Sales = product prices only, without shipping, "
               "so they are lower than the Revenue KPI.")


@st.cache_data
def load_geojson() -> dict:
    """Read the Brazil states GeoJSON once (cached: it's 3MB)."""
    with open(GEOJSON_PATH, encoding="utf-8") as f:
        return json.load(f)


def show_revenue_map(orders: pd.DataFrame) -> None:
    """Choropleth map of revenue by state. States without orders after the filters are shown in grey."""
    # Same rule as the KPIs: canceled and unavailable orders don't count
    valid = orders[~orders["order_status"].isin(EXCLUDED_STATUSES)]

    revenue = valid.groupby("customer_state", as_index=False)["payment_value"].sum()
    revenue["state_name"] = revenue["customer_state"].map(STATE_NAMES)

    fig = px.choropleth(
        revenue,
        geojson=load_geojson(),
        locations="customer_state",
        featureidkey="properties.sigla",
        color="payment_value",
        color_continuous_scale="Teal",
        hover_name="state_name",
        hover_data={"customer_state": False, "payment_value": ":,.2f"},
        labels={"customer_state": "State", "payment_value": "Revenue (R$)"},
        title="Revenue by state",
    )

    # Grey base layer with ALL the states, so the ones without orders
    # (because of the filters) still show up instead of disappearing
    all_states = list(STATE_NAMES)
    grey_layer = go.Choropleth(
        geojson=load_geojson(),
        locations=all_states,
        featureidkey="properties.sigla",
        z=[0] * len(all_states),                       # same value for all: we only want the colour
        colorscale=[[0, "#E5E7EB"], [1, "#E5E7EB"]],   # one flat light grey
        showscale=False,                               # don't add a second colour bar
        text=[STATE_NAMES[code] for code in all_states],
        hovertemplate="%{text}<br>No orders with these filters<extra></extra>",
    )
    fig.add_trace(grey_layer)

    # add_trace puts the new layer on top: move it to the bottom
    # so the coloured states are drawn over the grey ones
    fig.data = fig.data[-1:] + fig.data[:-1]
    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_layout(height=450, margin={"l": 0, "r": 0, "t": 40, "b": 0})
    st.plotly_chart(fig)


def build_state_summary(orders: pd.DataFrame) -> pd.DataFrame:
    """One row per customer state with the main KPIs (entregas_retrasos)."""
    # Same rule as the KPIs: canceled and unavailable orders don't count
    valid = orders[~orders["order_status"].isin(EXCLUDED_STATUSES)]

    summary = valid.groupby("customer_state", as_index=False).agg(
        orders=("order_id", "count"),
        revenue=("payment_value", "sum"),
        late_rate=("con_retraso", "mean"),       # <NA> skipped -> over delivered orders only
        review_score=("review_score", "mean"),
    )
    summary["avg_ticket"] = summary["revenue"] / summary["orders"]
    summary["late_pct"] = summary["late_rate"] * 100        # 0.067 -> 6.7 (easier to read)
    summary["state_name"] = summary["customer_state"].map(STATE_NAMES)

    # Final columns, in order, biggest revenue first
    columns = ["customer_state", "state_name", "orders", "revenue",
               "avg_ticket", "late_pct", "review_score"]
    return summary[columns].sort_values("revenue", ascending=False)


def show_state_summary(orders: pd.DataFrame) -> None:
    """Sortable table + CSV download of the state summary."""
    summary = build_state_summary(orders)

    # Top revenue = full bar; the others are proportional to it
    max_revenue = float(summary["revenue"].max())

    # st.dataframe is sortable out of the box: click a column header
    st.dataframe(
        summary,
        hide_index=True,
        column_config={
            "customer_state": st.column_config.TextColumn(
                "State", width="small", pinned=True, alignment="center"),   # stays visible on scroll
            "state_name": st.column_config.TextColumn("Name", alignment="center"),
            "orders": st.column_config.NumberColumn(
                "Orders", format="localized", alignment="center"),           # 41,000 with separator
            "revenue": st.column_config.ProgressColumn(
                "Revenue (R$)", format="localized", min_value=0, max_value=max_revenue,
                help="Sum of payment_value. The bar compares each state with the top one."),
            "avg_ticket": st.column_config.NumberColumn(
                "Average ticket", format="R$ %.2f", alignment="center"),
            "late_pct": st.column_config.NumberColumn(
                "Late deliveries", format="%.1f%%", alignment="center",
                help="Delivered after the estimated date / delivered orders."),
            "review_score": st.column_config.NumberColumn(
                "Avg. review", format="%.2f ⭐", alignment="center"),
        },
    )

    # The file has the raw numbers (no "R$" or "%"), so it opens cleanly in Excel or pandas
    st.download_button(
        "⬇️ Download CSV",
        data=summary.to_csv(index=False).encode("utf-8"),
        file_name="olist_summary_by_state.csv",
        mime="text/csv",
    )


# --- Page ---

# Must be the first st. call in the script
st.set_page_config(page_title="Olist dashboard", page_icon="📦", layout="wide")
st.title("📦 Olist dashboard")

show_etl_button()

data = load_all()

years, states = show_sidebar(data["entregas_retrasos"])
filtered = filter_data(data, years, states)

# Some combinations have no orders (e.g. 2016 + AC): stop with a message instead of empty charts
if filtered["entregas_retrasos"].empty:
    st.warning("No orders match these filters. Try another year or state.")
    st.stop()

# Shows when the ETL last ran: proves the dashboard picks up new data
last_run = datetime.fromtimestamp((OUTPUT_DIR / "entregas_retrasos.csv").stat().st_mtime)
st.caption(f"Data from the last ETL run: {last_run:%d/%m/%Y %H:%M}")

st.subheader("Key metrics")
show_kpis(compute_kpis(filtered["entregas_retrasos"]))
st.caption("KPIs exclude canceled and unavailable orders.")

# Each tab gets its own content; KPIs stay visible above them
tab_overview, tab_geo, tab_sellers, tab_table = st.tabs(
    ["📈 Overview", "🗺️ Geography", "🏪 Sellers & categories", "📋 Summary by state"]
)

with tab_overview:
    # Two charts side by side instead of one under the other
    left, right = st.columns(2)
    with left:
        show_customer_chart(filtered["clientes_actividad"])
    with right:
        show_time_chart(filtered["entregas_retrasos"])

with tab_geo:
    # Same rule as Overview: two charts in a tab -> side by side
    left, right = st.columns(2)
    with left:
        show_geography_chart(filtered["entregas_retrasos"])
    with right:
        show_revenue_map(filtered["entregas_retrasos"])

with tab_sellers:
    show_sellers_categories_chart(filtered["vendedores"], filtered["catalogo_productos"])

with tab_table:
    show_state_summary(filtered["entregas_retrasos"])