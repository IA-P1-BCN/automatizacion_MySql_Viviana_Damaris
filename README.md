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

## ⚙️ Instalación y uso

_Pendiente: se completará cuando esté el ETL._