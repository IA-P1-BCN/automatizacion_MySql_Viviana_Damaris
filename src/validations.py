import pandas as pd
from sqlalchemy import text

# Single statement and no ":" (text() would read it as a parameter)
PAYMENTS_TOTAL_SQL = "SELECT SUM(payment_value) FROM order_payments"

# Grain key of each dataset (must match the column names in queries/*.sql)
GRAIN_KEYS = {
    "clientes_actividad": ["customer_unique_id"],
    "vendedores": ["seller_id", "anio"],
    "catalogo_productos": ["categoria", "anio"],
    "entregas_retrasos": ["order_id"],
}


def check_grain(name: str, df: pd.DataFrame) -> None:
    """Raise ValueError if the grain key of the dataset has duplicates."""
    keys = GRAIN_KEYS[name]

    missing = [col for col in keys if col not in df.columns]
    if missing:
        raise ValueError(f"{name}: missing key columns {', '.join(missing)}")

    duplicates = int(df.duplicated(subset=keys).sum())
    if duplicates:
        raise ValueError(f"{name}: {duplicates} duplicated rows on {' + '.join(keys)}")


def check_revenue(df: pd.DataFrame, engine) -> None:
    """Raise ValueError if entregas_retrasos revenue != total in order_payments."""
    with engine.connect() as conn:
        payments_total = conn.execute(text(PAYMENTS_TOTAL_SQL)).scalar()

    payments_total = round(float(payments_total), 2)
    revenue_total = round(float(df["payment_value"].sum()), 2)

    if revenue_total != payments_total:
        raise ValueError(
            f"entregas_retrasos: revenue {revenue_total:,.2f} "
            f"!= order_payments {payments_total:,.2f} "
            f"(difference {revenue_total - payments_total:,.2f})"
        )


def validate_all(results: dict[str, pd.DataFrame], engine) -> None:
    """Run every validation on the exported datasets. Raise ValueError on the first failure."""
    for name, df in results.items():
        check_grain(name, df)

    check_revenue(results["entregas_retrasos"], engine)
    print("Validation OK: grain and revenue checks passed")
