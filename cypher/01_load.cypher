LOAD CSV WITH HEADERS FROM 'file:///drivers.csv' AS row
CALL {
  WITH row
  MERGE (dr:Driver {driver_id: row.driver_id})
  SET dr.tenure_weeks = toInteger(row.tenure_weeks),
      dr.avg_pace = toFloat(row.avg_pace),
      dr.rescue_rate = toFloat(row.rescue_rate),
      dr.safety_incidents = toInteger(row.safety_incidents)
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///weather.csv' AS row
CALL {
  WITH row
  MERGE (dy:Day {date: row.date})
  MERGE (w:Weather {date: row.date})
  SET w.station_zip=row.station_zip, w.precip_mm=toFloat(row.precip_mm),
      w.wind_mph=toFloat(row.wind_mph), w.snow_cm=toFloat(row.snow_cm),
      w.temp_f=toFloat(row.temp_f), w.storm_flag = row.storm_flag IN ['true','True']
  MERGE (dy)-[:HAS_WEATHER]->(w)
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///capacity.csv' AS row
CALL {
  WITH row
  MERGE (dy:Day {date: row.date})
  MERGE (c:Capacity {date: row.date})
  SET c.vans_available=toInteger(row.vans_available),
      c.callouts=toInteger(row.callouts),
      c.routes_planned=toInteger(row.routes_planned),
      c.routes_launched=toInteger(row.routes_launched)
  MERGE (dy)-[:HAS_CAPACITY]->(c)
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///shifts.csv' AS row
CALL {
  WITH row
  MATCH (dy:Day {date: row.date})
  MERGE (r:Route {route_id: row.route_id})
  MERGE (s:Shift {route_id: row.route_id, date: row.date})
  SET s.station_lane = row.station_lane,
      s.sort_delay_min = toInteger(row.sort_delay_min),
      s.sort_delay_flag = toInteger(row.sort_delay_min) > 25,
      s.van_id = row.van_id
  MERGE (r)-[:SCHEDULED_ON]->(s)
  MERGE (s)-[:OCCURS_ON]->(dy)
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///deliveries.csv' AS row
CALL {
  WITH row
  MERGE (r:Route {route_id: row.route_id})
  MERGE (dr:Driver {driver_id: row.driver_id})
  MERGE (d:Delivery {route_id: row.route_id})
  SET d.date = row.date,
      d.stops = toInteger(row.stops),
      d.packages = toInteger(row.packages),
      d.rts_on_time = row.rts_on_time IN ['true','True'],
      d.fail_reason = row.fail_reason
  MERGE (d)-[:ON_ROUTE]->(r)
  MERGE (r)-[:DRIVEN_BY]->(dr)
} IN TRANSACTIONS OF 1000 ROWS;

LOAD CSV WITH HEADERS FROM 'file:///rescues.csv' AS row
CALL {
  WITH row
  MERGE (rx:Rescue {event_id: row.event_id})
  MERGE (from:Route {route_id: row.from_route})
  MERGE (to:Route {route_id: row.to_route})
  SET rx.stops_transferred = toInteger(row.stops_transferred),
      rx.time_min = toInteger(row.time_min)
  MERGE (from)-[:RESCUED_BY]->(rx)-[:TO_ROUTE]->(to)
} IN TRANSACTIONS OF 1000 ROWS;
