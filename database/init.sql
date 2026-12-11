-- Smart Transit - database schema (owner: S2, Database + containerization)
-- Runs ONCE, automatically, when PostgreSQL starts on an EMPTY data volume
-- (mounted into /docker-entrypoint-initdb.d/). Matches app/models/models.py.

CREATE TABLE IF NOT EXISTS routes (
    id          SERIAL PRIMARY KEY,
    origin      VARCHAR(80)  NOT NULL,
    destination VARCHAR(80)  NOT NULL,
    price       INTEGER      NOT NULL DEFAULT 0 CHECK (price >= 0),
    CONSTRAINT uq_routes_origin_destination UNIQUE (origin, destination)
);

CREATE TABLE IF NOT EXISTS bookings (
    id             SERIAL PRIMARY KEY,
    booking_ref    VARCHAR(20)  NOT NULL UNIQUE,
    passenger_name VARCHAR(120) NOT NULL,
    email          VARCHAR(160),
    route_id       INTEGER      NOT NULL REFERENCES routes(id),
    travel_date    DATE         NOT NULL,
    quantity       INTEGER      NOT NULL CHECK (quantity BETWEEN 1 AND 10),
    status         VARCHAR(20)  NOT NULL DEFAULT 'CONFIRMED',
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tickets (
    id         SERIAL PRIMARY KEY,
    ticket_id  VARCHAR(20) NOT NULL UNIQUE,          -- value encoded in the QR code
    booking_id INTEGER     NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    status     VARCHAR(20) NOT NULL DEFAULT 'VALID', -- VALID -> USED (one-way)
    used_at    TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Audit log of every scan (valid or not). No FK on purpose: unknown ticket ids are logged too.
CREATE TABLE IF NOT EXISTS validations (
    id           SERIAL PRIMARY KEY,
    ticket_id    VARCHAR(40) NOT NULL,
    result       VARCHAR(10) NOT NULL,
    reason       VARCHAR(30) NOT NULL,
    validated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Indexes for the frequent lookups
CREATE INDEX IF NOT EXISTS idx_bookings_route      ON bookings(route_id);
CREATE INDEX IF NOT EXISTS idx_tickets_booking     ON tickets(booking_id);
CREATE INDEX IF NOT EXISTS idx_validations_ticket  ON validations(ticket_id);
CREATE INDEX IF NOT EXISTS idx_validations_time    ON validations(validated_at);

-- Monitoring helper: number of validations per day and result
CREATE OR REPLACE VIEW validation_stats AS
SELECT date_trunc('day', validated_at)::date AS day, result, reason, count(*) AS total
FROM validations
GROUP BY 1, 2, 3;

-- Sample routes (idempotent)
INSERT INTO routes (origin, destination, price) VALUES
    ('Tizi Ouzou', 'Algiers',     300),
    ('Algiers',    'Tizi Ouzou',  300),
    ('Tizi Ouzou', 'Bejaia',      500),
    ('Algiers',    'Oran',       1500),
    ('Algiers',    'Constantine',1800)
ON CONFLICT (origin, destination) DO NOTHING;
