-- Demo dataset for pg-mcp: a tiny shop that is safe to publish.
-- All names, emails and addresses below are synthetic.
--
-- The last section creates the read-only role used by the MCP server, so the
-- demo does not run as a superuser.

CREATE TABLE customers (
  id          serial PRIMARY KEY,
  full_name   text NOT NULL,
  email       text NOT NULL UNIQUE,
  country     text NOT NULL,
  created_at  date NOT NULL
);

CREATE TABLE products (
  id        serial PRIMARY KEY,
  name      text NOT NULL,
  category  text NOT NULL,
  price     numeric(10, 2) NOT NULL CHECK (price >= 0)
);

CREATE TABLE orders (
  id           serial PRIMARY KEY,
  customer_id  int NOT NULL REFERENCES customers (id),
  status       text NOT NULL CHECK (status IN ('paid', 'shipped', 'refunded', 'pending')),
  created_at   date NOT NULL,
  total        numeric(10, 2) NOT NULL
);

CREATE TABLE order_items (
  id          serial PRIMARY KEY,
  order_id    int NOT NULL REFERENCES orders (id),
  product_id  int NOT NULL REFERENCES products (id),
  quantity    int NOT NULL CHECK (quantity > 0),
  unit_price  numeric(10, 2) NOT NULL
);

-- 300 customers
INSERT INTO customers (full_name, email, country, created_at)
SELECT
  'Customer ' || i,
  'customer' || i || '@example.com',
  (ARRAY['DE', 'PL', 'US', 'UA', 'GB', 'FR'])[1 + (i % 6)],
  DATE '2025-01-01' + ((i * 7) % 300)
FROM generate_series(1, 300) AS i;

-- 60 products in 5 categories
INSERT INTO products (name, category, price)
SELECT
  'Product ' || i,
  (ARRAY['audio', 'cables', 'storage', 'network', 'accessories'])[1 + (i % 5)],
  (5 + (i * 13) % 240)::numeric + 0.99
FROM generate_series(1, 60) AS i;

-- 1200 orders spread over one year
INSERT INTO orders (customer_id, status, created_at, total)
SELECT
  1 + (i % 300),
  (ARRAY['paid', 'shipped', 'refunded', 'pending'])[1 + (i % 4)],
  DATE '2025-01-01' + (i % 365),
  0
FROM generate_series(1, 1200) AS i;

-- 1-3 items per order
INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT
  o.id,
  1 + ((o.id * 3 + g) % 60),
  1 + (g % 3),
  p.price
FROM orders o
CROSS JOIN generate_series(0, 1) AS g
JOIN products p ON p.id = 1 + ((o.id * 3 + g) % 60);

UPDATE orders o
SET total = COALESCE((SELECT SUM(oi.quantity * oi.unit_price) FROM order_items oi WHERE oi.order_id = o.id), 0);

CREATE INDEX ON orders (customer_id);
CREATE INDEX ON orders (created_at);
CREATE INDEX ON order_items (order_id);

-- ---------------------------------------------------------------------------
-- Read-only role for the MCP server
-- ---------------------------------------------------------------------------

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mcp_ro') THEN
    CREATE ROLE mcp_ro LOGIN PASSWORD 'demo_read_only' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
  END IF;
END
$$;

ALTER ROLE mcp_ro SET default_transaction_read_only = on;

GRANT CONNECT ON DATABASE demodb TO mcp_ro;
GRANT USAGE ON SCHEMA public TO mcp_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO mcp_ro;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO mcp_ro;

-- Belt and braces: the demo role must not create anything in public.
REVOKE CREATE ON SCHEMA public FROM mcp_ro;
