## 📐 Grano de cada dataset

| Dataset (CSV) | Cada fila es… | Clave única | Notas |
| :--- | :--- | :--- | :--- |
| `clientes_actividad.csv` | un cliente real | `customer_unique_id` | Se agrupa por `customer_unique_id` (96.096), no por `customer_id`, que es uno por pedido (99.441) |
| `catalogo_productos.csv` | una categoría | `categoria` | Los ~600 productos sin categoría se agrupan como `sin_categoria`. 2 categorías no tienen traducción al inglés |
| `vendedores.csv` | un vendedor | `seller_id` | Las ventas salen de `order_items` y se agrupan por `seller_id` |
| `entregas_retrasos.csv` | un pedido | `order_id` | Pagos, artículos y reseñas se agregan antes del JOIN para no duplicar pedidos |

**Validación del grano:** en cada ejecución, el ETL comprueba que la clave única no tenga duplicados.

## 🎯 KPIs

| KPI | Cómo se calcula | Dataset |
| :--- | :--- | :--- |
| Facturación total | Suma de `payment_value` | `entregas_retrasos` |
| Número de pedidos | Número de `order_id` | `entregas_retrasos` |
| Ticket medio | Facturación total / número de pedidos | `entregas_retrasos` |
| % entregas con retraso | Pedidos con entrega real > estimada / pedidos entregados | `entregas_retrasos` |