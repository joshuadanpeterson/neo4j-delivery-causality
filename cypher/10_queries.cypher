// Factor summary for failed deliveries
MATCH (d:Delivery {rts_on_time:false})-[:ON_ROUTE]->(r:Route)-[:SCHEDULED_ON]->(s:Shift)-[:OCCURS_ON]->(day:Day)-[:HAS_WEATHER]->(w:Weather),
      (day)-[:HAS_CAPACITY]->(c:Capacity),
      (r)-[:DRIVEN_BY]->(dr:Driver)
RETURN
  percentileCont(w.precip_mm,0.5) AS median_precip,
  avg(c.vans_available) AS avg_vans,
  avg(s.sort_delay_min) AS avg_sort_delay,
  avg(dr.tenure_weeks) AS avg_tenure,
  count(*) AS failed_deliveries
ORDER BY failed_deliveries DESC;

// Causal chain frequency (storm→sort_delay→rescue→fail)
MATCH (w:Weather {storm_flag:true})<-[:HAS_WEATHER]-(:Day)<-[:OCCURS_ON]-(s:Shift {sort_delay_flag:true})
<-[:SCHEDULED_ON]-(r:Route)-[:RESCUED_BY]->(:Rescue)-[:TO_ROUTE]->(:Route)<-[:ON_ROUTE]-(d:Delivery {rts_on_time:false})
RETURN count(*) AS chain_count;

// At-risk routes today (adjust $today)
WITH date() AS today
MATCH (day:Day {date: toString(today)})-[:HAS_WEATHER]->(w:Weather),
      (day)-[:HAS_CAPACITY]->(c:Capacity),
      (r:Route)-[:SCHEDULED_ON]->(:Shift)-[:OCCURS_ON]->(day),
      (r)-[:DRIVEN_BY]->(dr:Driver)
WITH r, w, c, dr,
     (CASE WHEN w.precip_mm>5 THEN 1 ELSE 0 END) +
     (CASE WHEN c.vans_available < c.routes_planned THEN 1 ELSE 0 END) +
     (CASE WHEN dr.tenure_weeks < 6 THEN 1 ELSE 0 END) AS risk_score
RETURN r.route_id AS route_id, risk_score
ORDER BY risk_score DESC LIMIT 30;
