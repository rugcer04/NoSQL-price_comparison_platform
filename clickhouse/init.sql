CREATE DATABASE IF NOT EXISTS price_comparison;

CREATE TABLE IF NOT EXISTS price_comparison.price_events
(
    ts               DateTime, 
    chain            LowCardinality(String), 
    chain_product_id String,
    product_id       String,
    category         LowCardinality(String), 
    regular_price    Decimal(10, 2),
    promo_price      Nullable(Decimal(10, 2)),
    promo_until      Nullable(Date),
    card_price       Nullable(Decimal(10, 2)),
    unit_price       Nullable(Decimal(10, 4)) 
)
ENGINE = MergeTree
ORDER BY (chain, product_id, ts);

CREATE TABLE IF NOT EXISTS price_comparison.user_events
(
    ts            DateTime,
    user_id       String,
    event_type    LowCardinality(String),
    product_id    Nullable(String),
    list_id       Nullable(String),
    query         Nullable(String),
    results_count Nullable(UInt32),
    savings       Nullable(Decimal(10, 2))
)
ENGINE = MergeTree
ORDER BY (event_type, ts);