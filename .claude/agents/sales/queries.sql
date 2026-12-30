-- The queries behind the sales brief. The session that starts the sales agent runs these, word for
-- word, and pastes the results; the agent itself has no database access. Read only, and no family
-- tables (tests/test_sales_agent.py).

-- name: funnel (Rhode Island camps by step, and all-time counts)
SELECT c.verification_status, count(*) AS camps, count(c.email) AS with_email, count(lc.camp_id) AS emailed, count(*) FILTER (WHERE lc.answered) AS answered FROM camps c LEFT JOIN (SELECT camp_id, bool_or(responded_at IS NOT NULL) AS answered FROM listing_confirmations WHERE kind = 'listing' GROUP BY camp_id) lc ON lc.camp_id = c.id WHERE c.is_active AND c.state = 'RI' GROUP BY 1 ORDER BY 1;

-- name: camps (every Rhode Island camp that is checked, confirmed or emailed)
SELECT c.id, c.name, c.city, c.season_year, c.verification_status, c.last_reviewed_date::date AS checked_on, lc.sent_at::date AS emailed_on, lc.status AS email_status, lc.responded_at::date AS answered_on, lc.expires_at::date AS link_expires FROM camps c LEFT JOIN LATERAL (SELECT * FROM listing_confirmations x WHERE x.camp_id = c.id AND x.kind = 'listing' ORDER BY x.sent_at DESC LIMIT 1) lc ON true WHERE c.is_active AND c.state = 'RI' AND (c.verification_status <> 'unverified' OR lc.id IS NOT NULL) ORDER BY lc.sent_at DESC NULLS LAST, c.name;

-- name: to_check (Rhode Island camps to check next: 2027 dates posted, an email, not checked yet)
SELECT c.id, c.name, c.city, c.website_url, count(s.id) AS sessions, min(s.start_date) AS first_session FROM camps c JOIN sessions s ON s.camp_id = c.id WHERE c.is_active AND c.state = 'RI' AND c.verification_status = 'unverified' AND c.email IS NOT NULL AND c.season_year = 2027 GROUP BY c.id ORDER BY count(s.id) DESC, c.name LIMIT 20;

-- name: replies (owner mail from the last 30 days, newest first)
SELECT m.id, c.name AS camp, m.sender_verified, m.subject, left(m.body, 1500) AS body, m.status, m.reason, m.received_at FROM owner_messages m LEFT JOIN camps c ON c.id = m.camp_id WHERE m.received_at > now() - interval '30 days' ORDER BY m.received_at DESC LIMIT 50;

-- name: stops (how many addresses we may not write to, by reason)
SELECT reason, count(*) FROM email_suppressions GROUP BY 1 ORDER BY 1;

-- name: inquiries (delivered to each camp, by channel; counts only)
SELECT c.name, i.channel, count(*) AS delivered, count(*) FILTER (WHERE i.billable) AS billable FROM inquiries i JOIN camps c ON c.id = i.camp_id WHERE i.delivered_at IS NOT NULL GROUP BY 1, 2 ORDER BY 3 DESC;

-- name: alerts (confirmed registration alerts per camp; counts only)
SELECT c.name, count(*) AS parents_waiting FROM registration_alerts a JOIN camps c ON c.id = a.camp_id WHERE a.confirmed_at IS NOT NULL AND a.unsubscribed_at IS NULL GROUP BY 1 ORDER BY 2 DESC;
