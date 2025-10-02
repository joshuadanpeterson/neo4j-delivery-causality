import streamlit as st, pandas as pd, plotly.graph_objects as go
from pyvis.network import Network
from neo4j_client import run_cypher
from utils import kpi_cards, bin_precip
import tempfile, os

st.set_page_config(page_title="Delivery Causality Graph", layout="wide")

st.title("Neo4j Delivery Causality Graph")
st.caption("Storm → Sort Delay → Capacity → Rescues → RTS Outcome")

# KPI card
factor_q = """
MATCH (d:Delivery {rts_on_time:false})-[:ON_ROUTE]->(r:Route)-[:SCHEDULED_ON]->(s:Shift)-[:OCCURS_ON]->(day:Day)-[:HAS_WEATHER]->(w:Weather),
      (day)-[:HAS_CAPACITY]->(c:Capacity),
      (r)-[:DRIVEN_BY]->(dr:Driver)
RETURN percentileCont(w.precip_mm,0.5) AS median_precip,
       avg(c.vans_available) AS avg_vans,
       avg(s.sort_delay_min) AS avg_sort_delay,
       avg(dr.tenure_weeks) AS avg_tenure,
       count(*) AS failed_deliveries
"""
fs = pd.DataFrame(run_cypher(factor_q))
cards = kpi_cards(fs)
col1,col2,col3,col4 = st.columns(4)
col1.metric("Median Precip (fail days)", f"{cards['median_precip']:.1f} mm")
col2.metric("Avg Sort Delay", f"{cards['avg_sort_delay']:.1f} min")
col3.metric("Avg Driver Tenure", f"{cards['avg_tenure']:.1f} wks")
col4.metric("Chain Count (storm→rescue→fail)", int(pd.DataFrame(run_cypher("""
MATCH (w:Weather {storm_flag:true})<-[:HAS_WEATHER]-(:Day)<-[:OCCURS_ON]-(s:Shift {sort_delay_flag:true})
<-[:SCHEDULED_ON]-(r:Route)-[:RESCUED_BY]->(:Rescue)-[:TO_ROUTE]->(:Route)<-[:ON_ROUTE]-(d:Delivery {rts_on_time:false})
RETURN count(*) AS chain_count
"""))["chain_count"].iloc[0]))

st.divider()

# Sankey: weather_bin -> sort_delay -> capacity_short -> rescue -> outcome
sankey_df = pd.DataFrame(run_cypher("""
MATCH (d:Delivery)-[:ON_ROUTE]->(r:Route)-[:SCHEDULED_ON]->(s:Shift)-[:OCCURS_ON]->(day:Day)-[:HAS_WEATHER]->(w:Weather),
      (day)-[:HAS_CAPACITY]->(c:Capacity)
WITH d, s, w, c,
     (w.precip_mm) AS precip,
     (s.sort_delay_flag) AS sd,
     (c.vans_available < c.routes_planned) AS cap_short,
     EXISTS( (r)-[:RESCUED_BY]->(:Rescue) ) AS rescued,
     (NOT d.rts_on_time) AS failed
RETURN precip, sd AS sort_delay, cap_short AS capacity_short, rescued AS rescue, failed AS failed
"""))
if not sankey_df.empty:
    sankey_df["weather_bin"] = sankey_df["precip"].apply(bin_precip)
    def b(v): return "Y" if v else "N"
    flow = sankey_df.groupby(["weather_bin","sort_delay","capacity_short","rescue","failed"]).size().reset_index(name="count")

    # Build nodes
    wb = sorted(flow["weather_bin"].unique().tolist())
    sd = ["SD:"+x for x in sorted(flow["sort_delay"].map(b).unique().tolist())]
    cs = ["CAP:"+x for x in sorted(flow["capacity_short"].map(b).unique().tolist())]
    rs = ["RES:"+x for x in sorted(flow["rescue"].map(b).unique().tolist())]
    fo = ["FAIL:"+x for x in sorted(flow["failed"].map(b).unique().tolist())]
    labels = wb+sd+cs+rs+fo

    idx = {lab:i for i,lab in enumerate(labels)}
    sources, targets, values = [],[],[]

    for _,r in flow.iterrows():
        s1 = idx[r["weather_bin"]]; t1 = idx["SD:"+b(r["sort_delay"])]; c=r["count"]
        s2 = idx["SD:"+b(r["sort_delay"])]; t2 = idx["CAP:"+b(r["capacity_short"])]
        s3 = idx["CAP:"+b(r["capacity_short"])]; t3 = idx["RES:"+b(r["rescue"])]
        s4 = idx["RES:"+b(r["rescue"])]; t4 = idx["FAIL:"+b(r["failed"])]
        sources += [s1,s2,s3,s4]; targets += [t1,t2,t3,t4]; values += [c,c,c,c]

    fig = go.Figure(data=[go.Sankey(node=dict(label=labels), link=dict(source=sources, target=targets, value=values))])
    st.subheader("Causal Flow (Sankey)")
    
    # Add legend/key for Sankey
    with st.expander("📋 Legend - How to Read This Diagram", expanded=False):
        st.markdown("""
        This Sankey diagram visualizes the causal flow from weather conditions through operational factors to delivery outcomes.
        
        **Flow Direction:** Left → Right (Weather → Sort Delays → Capacity → Rescues → Outcomes)
        
        **Abbreviations:**
        - **SD:Y/N**: Sort Delay (Yes/No) - whether route experienced sorting delays at station
        - **CAP:Y/N**: Capacity Shortage (Yes/No) - whether available vans < planned routes
        - **RES:Y/N**: Rescue (Yes/No) - whether route required rescue assistance from another driver
        - **FAIL:Y/N**: Failure (Yes/No) - whether delivery failed (RTS - Returned to Station)
        
        **Weather Bins:**
        - **0-2mm**: Light or no precipitation
        - **2-5mm**: Moderate precipitation  
        - **5-10mm**: Heavy precipitation
        - **10mm+**: Extreme precipitation (storm conditions)
        
        **Colors:**
        - Each node (box) is assigned a unique color automatically by Plotly
        - Flows (links) inherit colors from their source nodes
        - Flow opacity indicates relative volume - darker/more opaque = higher volume
        - Colors help visually distinguish different paths through the causal chain
        
        **How to Interpret:**
        - Width of flows represents volume of deliveries
        - Follow a path to see how weather conditions cascade through operational challenges
        - Hover over nodes and flows to see exact counts and percentages
        - Example: "10mm+" → "SD:Y" → "CAP:Y" → "RES:Y" → "FAIL:Y" shows complete causal chain
        """)
    
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# Path Explorer (PyVis) around failures on a selected date
st.subheader("Failure Path Explorer")
date_sel = st.text_input("Date (YYYY-MM-DD)", value=str(pd.Timestamp.today().date()))
q = """
MATCH (dy:Day {date:$date})<-[:OCCURS_ON]-(:Shift)<-[:SCHEDULED_ON]-(r:Route)<-[:ON_ROUTE]-(d:Delivery {rts_on_time:false})
OPTIONAL MATCH (dy)-[:HAS_WEATHER]->(w:Weather)
OPTIONAL MATCH (dy)-[:HAS_CAPACITY]->(c:Capacity)
OPTIONAL MATCH (r)-[:RESCUED_BY]->(rx:Rescue)-[:TO_ROUTE]->(to:Route)
RETURN d,r,rx,to,w,c LIMIT 200
"""
rows = run_cypher(q, {"date": date_sel})

from networkx import Graph
import networkx as nx
G = Graph()
for row in rows:
    def add(n, label):
        if not n: return
        props = dict(n)
        nid = props.get("route_id") or props.get("event_id") or props.get("date") or f"{label}:{len(G)}"
        G.add_node(nid, label=label)
        return nid
    d = row.get("d"); r=row.get("r"); rx=row.get("rx"); to=row.get("to"); w=row.get("w"); c=row.get("c")
    dn = add(d,"Delivery"); rn = add(r,"Route")
    if dn and rn: G.add_edge(dn,rn)
    if rx:
        rxn = add(rx,"Rescue"); 
        if rn and rxn: G.add_edge(rn,rxn)
    if to:
        ton = add(to,"Route") 
        if rx and ton: G.add_edge(add(rx,"Rescue"), ton)
    if w: G.add_edge("Day:"+date_sel, "Weather:"+date_sel)
    if c: G.add_edge("Day:"+date_sel, "Capacity:"+date_sel)

if len(G.nodes()) > 0:
    net = Network(height="550px", width="100%", directed=False)
    net.from_nx(G)
    try:
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "graph.html")
            net.save_graph(out)
            with open(out, 'r') as f:
                html_string = f.read()
            st.components.v1.html(html_string, height=550, scrolling=True)
    except Exception as e:
        st.error(f"Could not render graph: {e}")
        st.info(f"Found {len(G.nodes())} nodes and {len(G.edges())} edges for date {date_sel}")
else:
    st.info(f"No failure data found for date {date_sel}")

st.divider()

# At-Risk Routes Today
st.subheader("At-Risk Routes Today")
risk_q = """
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
ORDER BY risk_score DESC LIMIT 20
"""
risk = pd.DataFrame(run_cypher(risk_q))
st.dataframe(risk)
