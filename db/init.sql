-- Data tier bootstrap. Runs once, the first time the Postgres container starts
-- with an empty data volume (mounted into /docker-entrypoint-initdb.d).
-- The API also runs CREATE TABLE IF NOT EXISTS on startup, so this file is only
-- needed for local Docker Compose; on RDS the API creates the schema itself.

CREATE TABLE IF NOT EXISTS expenses (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(120)   NOT NULL,
    amount      NUMERIC(12, 2) NOT NULL,
    category    VARCHAR(50)    NOT NULL DEFAULT 'Other',
    spent_on    DATE           NOT NULL DEFAULT CURRENT_DATE,
    created_at  TIMESTAMPTZ    NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_expenses_spent_on ON expenses (spent_on DESC);
CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses (category);

INSERT INTO expenses (title, amount, category, spent_on) VALUES
    ('Monthly rent',        12000.00, 'Rent',          CURRENT_DATE - 10),
    ('Groceries',             1840.50, 'Food',          CURRENT_DATE - 6),
    ('Metro card recharge',    500.00, 'Transport',     CURRENT_DATE - 5),
    ('Electricity bill',      1120.00, 'Utilities',     CURRENT_DATE - 3),
    ('Movie night',            650.00, 'Entertainment', CURRENT_DATE - 2),
    ('Lunch with team',        420.00, 'Food',          CURRENT_DATE - 1);
