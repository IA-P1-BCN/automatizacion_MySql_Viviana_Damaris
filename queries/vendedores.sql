-- Grain: one row per seller per year. Key: seller_id + anio
-- Excludes canceled and unavailable orders
SELECT
    oi.seller_id,
    YEAR(o.order_purchase_timestamp) AS anio,
    s.seller_city,
    s.seller_state,
    COUNT(DISTINCT oi.order_id)   AS num_pedidos,
    COUNT(*)                      AS num_articulos,
    COUNT(DISTINCT oi.product_id) AS num_productos_distintos,
    ROUND(SUM(oi.price), 2)       AS ventas,
    ROUND(SUM(oi.freight_value), 2) AS flete
FROM order_items oi
    JOIN orders  o ON o.order_id  = oi.order_id
    JOIN sellers s ON s.seller_id = oi.seller_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
GROUP BY oi.seller_id, anio, s.seller_city, s.seller_state
ORDER BY anio, ventas DESC;