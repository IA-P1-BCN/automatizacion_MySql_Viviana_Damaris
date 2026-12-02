import os
import pandas as pd
from dotenv import load_dotenv          # lee las variables del archivo .env
from sqlalchemy import create_engine    # crea la conexión con MySQL

load_dotenv()  # carga DB_HOST, DB_USER... desde el .env

# Monta la dirección de la base de datos con los datos del .env
url = (
    f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)
engine = create_engine(url)

# Cada CSV de Kaggle -> nombre de su tabla en MySQL
tablas = {
    "olist_customers_dataset.csv": "customers",
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "olist_geolocation_dataset.csv": "geolocation",
    "product_category_name_translation.csv": "categoria_traduccion",
}

for archivo, tabla in tablas.items():
    df = pd.read_csv(f"kaggle/{archivo}")          # lee el CSV
    for c in df.columns:
        if c.endswith(("_date", "_timestamp", "_at")):
            df[c] = pd.to_datetime(df[c])          # convierte el texto en fecha real
    # Crea (o reemplaza) la tabla y mete las filas de 10.000 en 10.000
    df.to_sql(tabla, engine, if_exists="replace", index=False, chunksize=10000)
    print(f"✅ {tabla}: {len(df)} filas")