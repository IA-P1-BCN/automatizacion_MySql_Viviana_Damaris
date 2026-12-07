-- Grain: one row per real customer. Key: customer_unique_id
-- Excludes canceled and unavailable orders
WITH pagos AS (
    -- One row per order
    SELECT order_id, SUM(payment_value) AS total_pedido
    FROM order_payments
    GROUP BY order_id
),
pedidos AS (
    -- One row per valid order, numbered from newest to oldest for each customer
    SELECT
        c.customer_unique_id,
        c.customer_city,
        c.customer_state,
        o.order_purchase_timestamp,
        COALESCE(p.total_pedido, 0) AS total_pedido,
        ROW_NUMBER() OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY o.order_purchase_timestamp DESC, o.order_id
        ) AS rn
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    LEFT JOIN pagos p ON p.order_id = o.order_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
)
SELECT
    customer_unique_id,
    YEAR(MIN(order_purchase_timestamp)) AS anio_primer_pedido,
    MAX(CASE WHEN rn = 1 THEN customer_city END) AS customer_city,
    MAX(CASE WHEN rn = 1 THEN customer_state END) AS customer_state,
    COUNT(*) AS num_pedidos,
    ROUND(SUM(total_pedido), 2) AS total_pagado
FROM pedidos
GROUP BY customer_unique_id;