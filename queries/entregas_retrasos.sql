-- Grain: one row per order. Key: order_id
-- Includes all orders; payments, items and reviews are aggregated before joining
WITH pagos AS (
    SELECT order_id, SUM(payment_value) AS payment_value
    FROM order_payments
    GROUP BY order_id
),
articulos AS (
    SELECT order_id,
        COUNT(*) AS num_articulos,
        SUM(price) AS precio,
        SUM(freight_value) AS flete
    FROM order_items
    GROUP BY order_id
),
resenas AS (
    SELECT order_id, AVG(review_score) AS review_score
    FROM order_reviews
    GROUP BY order_id
)
SELECT
    o.order_id,
    c.customer_unique_id,
    c.customer_city,
    c.customer_state,
    o.order_status,
    o.order_purchase_timestamp,
    YEAR(o.order_purchase_timestamp) AS anio,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    COALESCE(p.payment_value, 0) AS payment_value,
    COALESCE(a.num_articulos, 0) AS num_articulos,
    COALESCE(a.precio, 0) AS precio,
    COALESCE(a.flete, 0) AS flete,
    r.review_score,
    CASE
        WHEN o.order_status = 'delivered'
        AND o.order_delivered_customer_date IS NOT NULL
        THEN DATE(o.order_delivered_customer_date) > DATE(o.order_estimated_delivery_date)
    END AS con_retraso
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
LEFT JOIN pagos p ON p.order_id = o.order_id
LEFT JOIN articulos a ON a.order_id = o.order_id
LEFT JOIN resenas r ON r.order_id = o.order_id;
