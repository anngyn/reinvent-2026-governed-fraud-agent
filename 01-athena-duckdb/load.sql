-- Run each statement with ./run_sql.sh "<statement>" (one statement per query).
-- 1. Run CREATE SCHEMA in the console, or without Database= in the query context.
CREATE SCHEMA fraud_lab;

CREATE TABLE fraud_lab.transactions (
    txn_id BIGINT, card_id VARCHAR, merchant_id VARCHAR,
    amount DECIMAL(12,2), country VARCHAR, device_id VARCHAR,
    ts TIMESTAMP)
  WITH (type = 'ICEBERG',
        location = 's3://<DATA_BUCKET>/iceberg/transactions/',
        'format-version' = '2');

-- 2,000,000 rows, 5,000 cards, 3 devices per card (never shared), spread over November 2026.
INSERT INTO fraud_lab.transactions
  SELECT i,
         'card-' || lpad(CAST(i % 5000 AS VARCHAR), 5, '0'),
         'm-'    || CAST(i % 800 AS VARCHAR),
         CAST(round(random() * 900 + 1, 2) AS DECIMAL(12,2)),
         CASE WHEN random() < 0.97 THEN 'US' ELSE 'BR' END,
         'dev-'  || CAST((i % 5000) * 3 + (i // 5000) % 3 AS VARCHAR),
         TIMESTAMP '2026-11-01 00:00:00' + to_seconds(CAST((i * 1297) % 2592000 AS BIGINT))
  FROM range(2000000) t(i);

-- The fraud pattern: card-00042 in 3 countries within 2 hours on one device, shared with card-03117.
INSERT INTO fraud_lab.transactions VALUES
  (9000001,'card-00042','m-901',412.50,'BR','dev-99001',TIMESTAMP '2026-11-30 21:05:00'),
  (9000002,'card-00042','m-902',388.00,'PT','dev-99001',TIMESTAMP '2026-11-30 21:40:00'),
  (9000003,'card-00042','m-903',499.99,'NG','dev-99001',TIMESTAMP '2026-11-30 22:55:00'),
  (9000004,'card-03117','m-904',120.00,'BR','dev-99001',TIMESTAMP '2026-11-30 23:10:00');
