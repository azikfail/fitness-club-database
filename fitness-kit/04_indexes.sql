USE fitness;
CREATE INDEX ix_visit_time ON visits(entered_at);
ANALYZE TABLE visits;
