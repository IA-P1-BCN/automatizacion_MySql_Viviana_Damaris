# 📦 Olist: automatización de datos con MySQL

Proyecto de Viviana y Damaris. Un ETL en Python lee los datos de Olist desde MySQL, ejecuta las consultas de `queries/`, valida el grano y guarda los resultados en `output/`, de donde los lee el dashboard.

Enunciado original: [docs/ENUNCIADO.md](docs/ENUNCIADO.md)

## 📐 Grano de cada dataset

| Dataset (CSV) | Cada fila es… | Clave única | Filtros | Notas |
| :--- | :--- | :--- | :--- | :--- |
| `clientes_actividad.csv` | un cliente real | `customer_unique_id` | `anio_primer_pedido`, `customer_state` | Se agrupa por `customer_unique_id`, no por `customer_id` (uno por pedido, 99.441). En la base hay 96.096 clientes reales; el CSV tiene algo menos porque se excluyen los que solo tienen pedidos cancelados o no disponibles. El estado es el de su último pedido |
| `catalogo_productos.csv` | una categoría por año | `categoria` + `anio` | `anio` | La clave es el nombre en portugués. El inglés es solo la etiqueta (`COALESCE` para las 2 categorías sin traducción). Los productos sin categoría van como `sin_categoria`. Excluye los pedidos `canceled` y `unavailable` |
| `vendedores.csv` | un vendedor por año | `seller_id` + `anio` | `anio`, `seller_state` | Las ventas salen de `order_items` (`price`) y se agrupan por `seller_id` y año. Excluye los pedidos `canceled` y `unavailable` |
| `entregas_retrasos.csv` | un pedido | `order_id` | `anio`, `customer_state` | Incluye todos los pedidos con su `order_status`. Pagos, artículos y reseñas se agregan antes del JOIN para no duplicar pedidos. Los pedidos sin pagos registrados tienen `payment_value = 0` |

## 🎯 KPIs

Todos excluyen los pedidos `canceled` y `unavailable`.

| KPI | Cómo se calcula | Dataset |
| :--- | :--- | :--- |
| Facturación total | Suma de `payment_value` | `entregas_retrasos` |
| Número de pedidos | Número de `order_id` | `entregas_retrasos` |
| Ticket medio | Facturación total / número de pedidos | `entregas_retrasos` |
| % entregas con retraso | Pedidos entregados con retraso / pedidos entregados | `entregas_retrasos` |

## 🧩 Decisiones

- **Año:** `anio` sale siempre de `order_purchase_timestamp`, en los 4 datasets.
- **Pedidos que cuentan:** `entregas_retrasos` guarda todos los pedidos, y los KPIs excluyen `canceled` y `unavailable` en el dashboard. En los datasets agregados (`clientes_actividad`, `catalogo_productos` y `vendedores`) esos pedidos se excluyen ya en la consulta, porque después no se pueden separar.
- **Retraso:** un pedido va con retraso si `DATE(order_delivered_customer_date) > DATE(order_estimated_delivery_date)`. Se compara solo la fecha porque la estimada no tiene hora.
- **Pedidos entregados:** el denominador del % de retraso son los pedidos con `order_status = 'delivered'` y `order_delivered_customer_date IS NOT NULL`.
- **Dos facturaciones:** los KPIs usan `payment_value` (lo que paga el cliente, envío incluido) y `vendedores` usa `price` (solo el producto). Las cifras no coinciden, y es lo esperado.
- **Estado del cliente:** si un cliente compró desde varios estados, se usa el estado de su último pedido.
- **Año del cliente:** `anio_primer_pedido` es el año de su primera compra (sin contar pedidos cancelados o no disponibles).

## ✅ Validación del grano

En cada ejecución, el ETL comprueba:
1. **Que no haya duplicados** en la clave única de cada dataset (también en las claves compuestas).
2. **Que la facturación cuadre:** la suma de `payment_value` en `entregas_retrasos` es igual a `SUM(payment_value)` de `order_payments`, redondeando ambas a 2 decimales para evitar diferencias de céntimos. Se usa `LEFT JOIN` con `COALESCE(..., 0)` para no perder los pedidos sin pagos registrados.

## 🔄 Cómo funciona la automatización

```
MySQL (base olist) → queries/*.sql → src/olist_ETL.py → output/*.csv → dashboard/app.py
```

1. `main.py` llama a `export_all()` (`src/olist_ETL.py`).
2. Se conecta a MySQL con los datos del `.env` (`src/config.py`).
3. Ejecuta cada consulta de `queries/` y guarda el resultado en `output/<nombre>.csv`.
4. Valida el grano y la facturación (`src/validations.py`). Si algo no cuadra, se para con un error.
5. El dashboard lee los CSV de `output/`.

Cuando cambian los datos en MySQL, basta con volver a ejecutar el ETL, con `python main.py` o con el botón **🔄 Re-run ETL** del dashboard: los CSV se sobrescriben y el dashboard muestra los datos nuevos sin reiniciarlo.

## 🗂️ Estructura del proyecto

```
├── main.py                 # ejecuta el ETL (genera los CSV)
├── src/
│   ├── config.py           # conexión a MySQL desde .env
│   ├── olist_ETL.py        # ejecuta las consultas y guarda los CSV
│   └── validations.py      # valida el grano y la facturación
├── queries/                # una consulta SQL por dataset
├── scripts/load_olist.py   # carga los CSV de Kaggle en MySQL (una vez)
├── output/                 # CSV generados (no se suben a Git)
├── dashboard/
│   ├── app.py              # dashboard Streamlit
│   ├── assets/             # GeoJSON de Brasil para el mapa
│   └── README.md           # guía del dashboard
├── docs/ENUNCIADO.md       # enunciado original
├── requirements.txt
└── .env.example            # plantilla de credenciales
```

## ⚙️ Instalación

**Requisitos:** Python 3.14 y MySQL 8 o superior.

1. **Clona el repo y crea el entorno virtual**

   ```bash
   git clone https://github.com/IA-P1-BCN/automatizacion_MySql_Viviana_Damaris.git
   cd automatizacion_MySql_Viviana_Damaris
   python3 -m venv .venv
   source .venv/bin/activate        # en fish: source .venv/bin/activate.fish
   pip install -r requirements.txt
   ```

2. **Configura el `.env`**

   ```bash
   cp .env.example .env
   ```

   Edita `.env` con tus datos de MySQL (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`). El `.env` no se sube a Git.

3. **Descarga el dataset**

   Descarga [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (necesitas una cuenta gratuita de Kaggle) y descomprime los 9 CSV en `kaggle/`.

4. **Crea la base de datos en MySQL**

   ```sql
   CREATE DATABASE olist CHARACTER SET utf8mb4;
   ```

5. **Carga los CSV en MySQL** (desde la raíz del repo)

   ```bash
   python scripts/load_olist.py
   ```

   Crea las 9 tablas y al final comprueba que `orders` tiene 99.441 filas. Tarda un poco por `geolocation` (1 millón de filas).

## ▶️ Uso

```bash
python main.py                    # genera los CSV en output/
streamlit run dashboard/app.py    # abre el dashboard
```

Qué muestra el dashboard y cómo usarlo: [Guía del dashboard](dashboard/README.md).

Si todo va bien, verás las filas de cada dataset, `Validation OK: grain and revenue checks passed` y `Done. CSV files saved in output/`.

Si algo falla, el script termina con código 1 y un mensaje `ERROR:` que indica qué revisar:

| Mensaje | Qué revisar |
| :--- | :--- |
| `Missing variables in .env` | Que el `.env` exista y tenga todas las variables |
| `Cannot connect to MySQL` | Que MySQL esté arrancado y que host, puerto, usuario y contraseña sean correctos |
| `Query file not found` | Que estén los 4 `.sql` en `queries/` |
| `SQL error` | Que la base tenga las tablas cargadas (paso 5) |
| `Data check failed` | La validación del grano o de la facturación: no uses los CSV de `output/` |