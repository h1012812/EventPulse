
-- EventPulse Data Warehouse

-- Remove old tables before recreating the warehouse
DROP TABLE IF EXISTS fact_ticket_sales;
DROP TABLE IF EXISTS fact_checkins;
DROP TABLE IF EXISTS fact_sessions;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_event;
DROP TABLE IF EXISTS dim_date;


-- 1. Customer Dimension
CREATE TABLE dim_customer (
    customer_key INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id TEXT UNIQUE,
    email_hash TEXT,
    city TEXT,
    region TEXT,
    signup_date DATE
);


-- 2. Event Dimension
CREATE TABLE dim_event (
    event_key INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT UNIQUE,
    title TEXT,
    category TEXT,
    organizer TEXT,
    venue TEXT,
    city TEXT,
    region TEXT,
    capacity INTEGER,
    start_ts DATETIME
);


-- 3. Date Dimension
CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,
    date DATE,
    weekday TEXT,
    month INTEGER
);


-- 4. Ticket Sales Fact
CREATE TABLE fact_ticket_sales (
    sales_key INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id TEXT,
    order_id TEXT,
    date_key INTEGER,
    customer_key INTEGER,
    event_key INTEGER,
    seat_class TEXT,
    price REAL,
    payment_method TEXT,
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    FOREIGN KEY (event_key) REFERENCES dim_event(event_key)
);


-- 5. Check-ins Fact
CREATE TABLE fact_checkins (
    checkin_key INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id TEXT,
    event_key INTEGER,
    date_key INTEGER,
    scan_ts DATETIME,
    gate TEXT,
    FOREIGN KEY (event_key) REFERENCES dim_event(event_key),
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key)
);


-- 6. Sessions Fact
CREATE TABLE fact_sessions (
    session_key INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    customer_key INTEGER,
    date_key INTEGER,
    viewed INTEGER,
    added_to_cart INTEGER,
    reached_checkout INTEGER,
    purchased INTEGER,
    FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key)
);
