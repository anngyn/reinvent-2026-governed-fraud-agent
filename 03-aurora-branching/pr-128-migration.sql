ALTER TABLE fraud_cases ADD COLUMN risk_score SMALLINT CHECK (risk_score BETWEEN 0 AND 100);
CREATE INDEX CONCURRENTLY idx_cases_card_score ON fraud_cases (card_id, risk_score DESC);
