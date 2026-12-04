from pathlib import Path

import pandas as pd
from sqlalchemy import text

from src.config import get_engine
from src.validations import validate_all

BASE_DIR = Path(__file__).resolve().parent.parent
QUERIES_DIR = BASE_DIR / "queries"
OUTPUT_DIR = BASE_DIR / "output"
DATASETS = (
    "clientes_actividad",
    "vendedores",
    "catalogo_productos",
    "entregas_retrasos",
)


def export_query(name: str, engine) -> pd.DataFrame:
    """Run queries/<name>.sql and save the result to output/<name>.csv."""
    sql = (QUERIES_DIR / f"{name}.sql").read_text(encoding="utf-8")
    if not sql.strip():
        raise ValueError(f"Query file {name}.sql is empty")
    df = pd.read_sql_query(text(sql), engine)
    OUTPUT_DIR.mkdir(exist_ok=True)
    df.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)
    return df


def export_all() -> dict[str, pd.DataFrame]:
    """Export every dataset and return the DataFrames by name."""
    engine = get_engine()
    results = {}
    for name in DATASETS:
        results[name] = export_query(name, engine)
        print(f"{name}: {len(results[name])} rows")
    validate_all(results, engine)
    return results
