-- Grain: one row per product category per year. Key: categoria + anio
-- Excludes canceled and unavailable orders
-- categoria is the Portuguese name; categoria_en is only the label
SELECT
    COALESCE(p.product_category_name, 'sin_categoria') AS categoria,
    COALESCE(t.product_category_name_english,
             p.product_category_name,
             'sin_categoria')         AS categoria_en,
    YEAR(o.order_purchase_timestamp)  AS anio,
    COUNT(DISTINCT oi.order_id)       AS num_pedidos,
    COUNT(*)                          AS num_articulos,
    COUNT(DISTINCT oi.product_id)     AS num_productos_distintos,
    ROUND(SUM(oi.price), 2)           AS ventas,
    ROUND(SUM(oi.freight_value), 2)   AS flete
FROM order_items oi
    JOIN orders   o ON o.order_id   = oi.order_id
    JOIN products p ON p.product_id = oi.product_id
    -- LEFT JOIN: keeps the 2 categories without translation and products without category
    LEFT JOIN categoria_traduccion t
        ON t.product_category_name = p.product_category_name
WHERE o.order_status NOT IN ('canceled', 'unavailable')
-- categoria_en goes in GROUP BY because the tables have no primary key (ONLY_FULL_GROUP_BY)
GROUP BY categoria, categoria_en, anio
ORDER BY anio, ventas DESC;
