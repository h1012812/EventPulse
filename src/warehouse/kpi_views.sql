-- EventPulse KPI views (Phase 5, Member 2)
-- One saved query (view) per KPI, built on the warehouse tables.
-- Create or refresh them with:  python src/warehouse/create_views.py
-- Use them like a table:         SELECT * FROM kpi_daily_revenue;

DROP VIEW IF EXISTS kpi_overview;
DROP VIEW IF EXISTS kpi_daily_revenue;
DROP VIEW IF EXISTS kpi_top_categories;
DROP VIEW IF EXISTS kpi_conversion_rate;
DROP VIEW IF EXISTS kpi_conversion_funnel;
DROP VIEW IF EXISTS kpi_attendance;
DROP VIEW IF EXISTS kpi_no_show_rate;
DROP VIEW IF EXISTS kpi_booking_lead_time;
DROP VIEW IF EXISTS kpi_peak_arrival;
DROP VIEW IF EXISTS kpi_revenue_by_region;
DROP VIEW IF EXISTS v_ticket_attendance;


-- Helper: every ticket bought on or before its event day, marked attended (1) or not (0).
-- Tickets "bought" after the event date can't be used, so they are left out of
-- attendance, no-show and lead-time numbers (they still count as revenue).
CREATE VIEW v_ticket_attendance AS
SELECT
    s.ticket_id,
    s.event_key,
    d.date              AS sale_date,
    date(e.start_ts)    AS event_date,
    CASE WHEN EXISTS (
        SELECT 1 FROM fact_checkins c WHERE c.ticket_id = s.ticket_id
    ) THEN 1 ELSE 0 END AS attended
FROM fact_ticket_sales s
JOIN dim_date  d ON d.date_key  = s.date_key
JOIN dim_event e ON e.event_key = s.event_key
WHERE d.date <= date(e.start_ts);


-- 1. Total daily revenue (required): sum of ticket prices per day
CREATE VIEW kpi_daily_revenue AS
SELECT
    d.date,
    COUNT(*)                AS tickets_sold,
    ROUND(SUM(s.price), 2)  AS revenue
FROM fact_ticket_sales s
JOIN dim_date d ON d.date_key = s.date_key
GROUP BY d.date
ORDER BY d.date;


-- 2. Top-selling categories (required): tickets sold per category, ranked
CREATE VIEW kpi_top_categories AS
SELECT
    RANK() OVER (ORDER BY COUNT(*) DESC)  AS rank,
    e.category,
    COUNT(*)                              AS tickets_sold,
    ROUND(SUM(s.price), 2)                AS revenue
FROM fact_ticket_sales s
JOIN dim_event e ON e.event_key = s.event_key
GROUP BY e.category
ORDER BY rank;


-- 3. Conversion rate (required): visits with a paid purchase / visits that viewed an event
CREATE VIEW kpi_conversion_rate AS
SELECT
    SUM(viewed)                                    AS visits_viewed,
    SUM(CASE WHEN viewed = 1 AND purchased = 1 THEN 1 ELSE 0 END) AS visits_purchased,
    ROUND(1.0 * SUM(CASE WHEN viewed = 1 AND purchased = 1 THEN 1 ELSE 0 END)
          / NULLIF(SUM(viewed), 0), 4)             AS conversion_rate
FROM fact_sessions;


-- 3b. Conversion funnel: visits reaching each step, per day and customer region
--     (feeds the funnel chart and lets the dashboard filter by date and region)
CREATE VIEW kpi_conversion_funnel AS
SELECT
    d.date,
    c.region                 AS customer_region,
    SUM(f.viewed)            AS viewed,
    SUM(f.added_to_cart)     AS added_to_cart,
    SUM(f.reached_checkout)  AS reached_checkout,
    SUM(f.purchased)         AS purchased
FROM fact_sessions f
JOIN dim_date     d ON d.date_key     = f.date_key
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY d.date, c.region;


-- 4. Attendance: tickets sold vs tickets scanned at the gate, per event
CREATE VIEW kpi_attendance AS
SELECT
    e.event_id,
    e.title,
    e.category,
    e.region,
    t.event_date,
    COUNT(*)                                AS tickets_sold,
    SUM(t.attended)                         AS attended,
    COUNT(*) - SUM(t.attended)              AS no_shows,
    ROUND(1.0 * SUM(t.attended) / COUNT(*), 4) AS attendance_rate
FROM v_ticket_attendance t
JOIN dim_event e ON e.event_key = t.event_key
GROUP BY e.event_key
ORDER BY tickets_sold DESC;


-- 5. No-show rate: 1 - (tickets scanned / tickets sold), all events together
CREATE VIEW kpi_no_show_rate AS
SELECT
    COUNT(*)                                       AS tickets_sold,
    SUM(attended)                                  AS tickets_scanned,
    ROUND(1 - 1.0 * SUM(attended) / COUNT(*), 4)   AS no_show_rate
FROM v_ticket_attendance;


-- 6. Sell-through rate (tickets sold / capacity) is NOT included:
--    dim_event.capacity is empty because events.csv has no capacity column.
--    Add capacity in gen_events.py and this becomes one more view.


-- 7. Booking lead time: average days between buying and the event, per category
CREATE VIEW kpi_booking_lead_time AS
SELECT * FROM (
    SELECT
        e.category,
        COUNT(*)                                                        AS tickets,
        ROUND(AVG(julianday(t.event_date) - julianday(t.sale_date)), 1) AS avg_lead_days
    FROM v_ticket_attendance t
    JOIN dim_event e ON e.event_key = t.event_key
    GROUP BY e.category
    UNION ALL
    SELECT
        'All categories',
        COUNT(*),
        ROUND(AVG(julianday(event_date) - julianday(sale_date)), 1)
    FROM v_ticket_attendance
)
ORDER BY avg_lead_days DESC;


-- 8. Peak arrival time: people arriving at the gate per 15-minute slot
--    (first scan per ticket, so a repeated scan isn't counted twice)
CREATE VIEW kpi_peak_arrival AS
WITH first_scan AS (
    SELECT ticket_id, MIN(scan_ts) AS scan_ts
    FROM fact_checkins
    GROUP BY ticket_id
)
SELECT
    printf('%02d:%02d',
           CAST(strftime('%H', scan_ts) AS INTEGER),
           (CAST(strftime('%M', scan_ts) AS INTEGER) / 15) * 15)  AS time_slot,
    COUNT(*)                                                      AS arrivals
FROM first_scan
GROUP BY time_slot
ORDER BY time_slot;


-- 9. Revenue by region: daily revenue split by the event's region
CREATE VIEW kpi_revenue_by_region AS
SELECT
    d.date,
    e.region,
    COUNT(*)                AS tickets_sold,
    ROUND(SUM(s.price), 2)  AS revenue
FROM fact_ticket_sales s
JOIN dim_date  d ON d.date_key  = s.date_key
JOIN dim_event e ON e.event_key = s.event_key
GROUP BY d.date, e.region
ORDER BY d.date, e.region;


-- Overview: the four numbers for the dashboard's KPI cards
CREATE VIEW kpi_overview AS
SELECT
    (SELECT ROUND(SUM(price), 2) FROM fact_ticket_sales)  AS total_revenue,
    (SELECT COUNT(*) FROM fact_ticket_sales)              AS tickets_sold,
    (SELECT conversion_rate FROM kpi_conversion_rate)     AS conversion_rate,
    (SELECT no_show_rate FROM kpi_no_show_rate)           AS no_show_rate;
