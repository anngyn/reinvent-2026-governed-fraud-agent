-- Run once on the PARENT cluster as the master user. Branches copy the parent at creation.
CREATE TABLE fraud_cases (
  case_id     BIGSERIAL PRIMARY KEY,
  card_id     TEXT NOT NULL,
  verdict     TEXT NOT NULL CHECK (verdict IN ('fraud','suspicious','clear')),
  summary     TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE USER migrator;
GRANT rds_iam TO migrator;
-- GRANT ALL is not enough for migrations: ALTER TABLE needs ownership, CREATE INDEX needs CREATE on the schema.
ALTER TABLE fraud_cases OWNER TO migrator;
GRANT CREATE ON SCHEMA public TO migrator;
INSERT INTO fraud_cases (card_id, verdict, summary)
  SELECT 'card-' || lpad((g % 5000)::text, 5, '0'), (ARRAY['fraud','suspicious','clear'])[1 + g % 3], 'seed row ' || g
  FROM generate_series(1, 50000) g;
