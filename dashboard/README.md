# 📊 Dashboard de Olist

Dashboard interactivo hecho con Streamlit y Plotly. Lee los 4 CSV que genera el ETL en `output/` y no se conecta directamente a MySQL: si los CSV existen, funciona aunque MySQL esté apagado.

## ▶️ Cómo ejecutarlo

Desde la raíz del repo, con el entorno virtual activado:

```bash
python main.py                    # genera los CSV en output/ (solo la primera vez o cuando cambian los datos)
streamlit run dashboard/app.py    # abre el dashboard en el navegador
```

Si falta algún CSV, el dashboard muestra un aviso con los archivos que faltan y se para hasta que ejecutes `python main.py`.

## 🎛️ Filtros (barra lateral)

| Filtro | Qué hace |
| :--- | :--- |
| **Year** | Uno o varios años de compra (`anio`) |
| **State** | Uno o varios estados, con su nombre completo (por ejemplo `SP · São Paulo`) |

- Si un filtro está vacío, se muestran todos los datos.
- El estado es el **del cliente**, salvo en el gráfico de vendedores, donde es el **del vendedor**.
- Las categorías solo se filtran por año (`catalogo_productos` no tiene estado).
- Los clientes se filtran por el año de su **primer pedido** (`anio_primer_pedido`).

## 🎯 KPIs

Cuatro métricas arriba del todo. Excluyen los pedidos `canceled` y `unavailable` y responden a los filtros. Cómo se calcula cada una: [README principal → KPIs](../README.md#-kpis).

| KPI | Qué mide |
| :--- | :--- |
| **Revenue** | Facturación total: suma de `payment_value` (envío incluido) |
| **Orders** | Número de pedidos |
| **Average ticket** | Facturación / número de pedidos |
| **Late deliveries** | % de pedidos entregados después de la fecha estimada |

## 📈 Gráficos

Debajo de los KPIs, los gráficos están organizados en pestañas:

| Pestaña | Gráfico | Qué muestra | Dataset | Opciones |
| :--- | :--- | :--- | :--- | :--- |
| **📈 Overview** | Customers | Cuántos clientes compran 1, 2, 3 o 4+ veces | `clientes_actividad` | |
| | Trends over time | Evolución mensual | `entregas_retrasos` | Pedidos, facturación o días de entrega |
| **🗺️ Geography** | Top 10 | Top 10 por facturación | `entregas_retrasos` | Estados o ciudades |
| | Revenue map | Mapa de Brasil con la facturación de cada estado | `entregas_retrasos` | |
| **🏪 Sellers & categories** | Top 10 | Top 10 por ventas | `vendedores`, `catalogo_productos` | Vendedores o categorías |
| **📋 Summary by state** | Tabla | Ver [Tabla resumen por estado](#-tabla-resumen-por-estado) | `entregas_retrasos` | |

Las opciones de cada gráfico están justo debajo de él. Al pasar el ratón por un gráfico se ven los valores exactos.

En el **mapa**, los estados sin pedidos con los filtros aplicados se ven en gris en vez de desaparecer.

> [!NOTE]
> **Revenue y Sales no coinciden, y es lo esperado.** *Revenue* es lo que paga el cliente (`payment_value`, envío incluido). *Sales* (vendedores y categorías) es solo el precio de los productos (`price`).

> [!NOTE]
> En *Trends over time*, los primeros meses (finales de 2016) y los últimos (septiembre y octubre de 2018) tienen muy pocos pedidos porque el dataset empieza y termina ahí. No son caídas reales.

## 📋 Tabla resumen por estado

Una fila por estado del cliente con pedidos, facturación, ticket medio, % de entregas con retraso y nota media de las reseñas.

- **Ordenar:** clic en la cabecera de una columna.
- **Barra en Revenue:** compara cada estado con el que más factura según los filtros aplicados.
- **Descargar:** el botón **⬇️ Download CSV** descarga la tabla con los números sin formato, lista para Excel o pandas.

## 🔄 Actualizar los datos

Cuando cambian los datos en MySQL hay dos formas de actualizar el dashboard:

1. **Desde el dashboard:** botón **🔄 Re-run ETL** de la barra lateral. Ejecuta `main.py` con el mismo Python del entorno virtual y muestra *ETL finished. Data updated.* o, si falla, el mensaje `ERROR:` de `main.py` (por ejemplo, si MySQL no está arrancado).
2. **Desde la terminal:** `python main.py` y recargar la página.

No hace falta reiniciar Streamlit. Los CSV se leen con `@st.cache_data`, y la caché usa la fecha de modificación de cada archivo: cuando el ETL los reescribe, el dashboard carga los datos nuevos. La fecha de la última ejecución aparece debajo del título.

## 🗂️ Archivos

| Archivo | Para qué sirve |
| :--- | :--- |
| `app.py` | Código del dashboard |
| `assets/brazil-states.geojson` | Forma de los 27 estados para el mapa (fuente: [codeforamerica/click_that_hood](https://github.com/codeforamerica/click_that_hood)) |