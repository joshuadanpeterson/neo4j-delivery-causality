CREATE INDEX route_idx IF NOT EXISTS FOR (r:Route) ON (r.route_id);
CREATE INDEX driver_idx IF NOT EXISTS FOR (d:Driver) ON (d.driver_id);
CREATE INDEX day_idx IF NOT EXISTS FOR (d:Day) ON (d.date);
