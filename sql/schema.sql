CREATE TABLE calendar (
    date TEXT PRIMARY KEY NOT NULL
        CHECK (date(date, '+0 days') IS date AND substr(date, 1, 4) <> '0000')
) STRICT;

CREATE TABLE products (
    product_id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(product_id)) > 0),
    category TEXT NOT NULL CHECK (length(trim(category)) > 0)
) STRICT;

CREATE TABLE orders (
    order_id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(order_id)) > 0),
    date TEXT NOT NULL REFERENCES calendar(date),
    region TEXT NOT NULL CHECK (region IN ('Miền Bắc', 'Miền Trung', 'Miền Nam')),
    status TEXT NOT NULL CHECK (status IN ('COMPLETED', 'CANCELLED')),
    customer_id TEXT CHECK (length(trim(customer_id)) > 0)
) STRICT;

CREATE TABLE lines (
    line_id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(line_id)) > 0),
    order_id TEXT NOT NULL REFERENCES orders(order_id),
    product_id TEXT NOT NULL REFERENCES products(product_id),
    qty INTEGER NOT NULL CHECK (qty > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price >= 0),
    cost INTEGER CHECK (cost >= 0),
    discount_vnd INTEGER NOT NULL CHECK (discount_vnd BETWEEN 0 AND qty * unit_price)
) STRICT;

CREATE TABLE returns (
    return_id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(return_id)) > 0),
    line_id TEXT NOT NULL REFERENCES lines(line_id),
    date TEXT NOT NULL REFERENCES calendar(date),
    qty INTEGER NOT NULL CHECK (qty > 0),
    refund_vnd INTEGER NOT NULL CHECK (refund_vnd >= 0)
) STRICT;

CREATE TABLE fact_events (
    event_id TEXT PRIMARY KEY NOT NULL,
    event_type TEXT NOT NULL CHECK (event_type IN ('SALE', 'RETURN')),
    event_date TEXT NOT NULL REFERENCES calendar(date),
    order_id TEXT NOT NULL REFERENCES orders(order_id),
    line_id TEXT NOT NULL REFERENCES lines(line_id),
    return_id TEXT REFERENCES returns(return_id),
    category TEXT NOT NULL,
    region TEXT NOT NULL,
    revenue_vnd INTEGER NOT NULL,
    CHECK (
        (event_type = 'SALE' AND return_id IS NULL
            AND event_id = 'SALE:' || line_id AND revenue_vnd >= 0)
        OR
        (event_type = 'RETURN' AND return_id IS NOT NULL
            AND event_id = 'RETURN:' || return_id AND revenue_vnd <= 0)
    )
) STRICT;

CREATE INDEX fact_events_by_date ON fact_events(event_date);
CREATE INDEX fact_events_by_order ON fact_events(order_id);
