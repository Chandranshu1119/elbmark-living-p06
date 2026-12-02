-- Staging for synthetic web events and sessions (p06_staging). Views only, no data copied.
-- Checks (2026-12-02): 835,079 events, unique event_id; 208,475 sessions, unique session_id, no negative durations;
-- 3,634 events without session are all order_confirmed (server-side) and have a transaction_id.

CREATE OR REPLACE VIEW `project-f7c3b2b3-28fe-443e-b14.p06_staging.stg_web_events_synthetic`
OPTIONS(description='Synthetic web events, standardised to the shared web event schema') AS
SELECT event_id, session_id, customer_id, occurred_at,
  DATE(occurred_at, 'Europe/Berlin') AS occurred_date_berlin,
  event_type AS event_name, product_id, cart_id, order_id AS transaction_id, quantity,
  source AS capture_channel, source = 'server' AS is_server_side,
  session_id IS NOT NULL AS has_session, 'synthetic' AS data_source
FROM `project-f7c3b2b3-28fe-443e-b14.p06_raw.web_events`;

CREATE OR REPLACE VIEW `project-f7c3b2b3-28fe-443e-b14.p06_staging.stg_sessions`
OPTIONS(description='Synthetic sessions with duration, Berlin date and known-customer flag') AS
SELECT session_id, customer_id, anonymous_visitor_id, campaign_id, started_at, ended_at,
  DATE(started_at) AS session_date_utc, DATE(started_at, 'Europe/Berlin') AS session_date_berlin,
  TIMESTAMP_DIFF(ended_at, started_at, SECOND) AS duration_seconds,
  device, landing_page, identity_mode, customer_id IS NOT NULL AS is_known_customer,
  'synthetic' AS data_source
FROM `project-f7c3b2b3-28fe-443e-b14.p06_raw.sessions`;

CREATE OR REPLACE VIEW `project-f7c3b2b3-28fe-443e-b14.p06_staging.stg_orders_confirmed_events`
OPTIONS(description='order_confirmed events recorded server-side without a session') AS
SELECT event_id, customer_id, occurred_at, DATE(occurred_at, 'Europe/Berlin') AS occurred_date_berlin,
  transaction_id, capture_channel
FROM `project-f7c3b2b3-28fe-443e-b14.p06_staging.stg_web_events_synthetic`
WHERE event_name = 'order_confirmed' AND session_id IS NULL;
