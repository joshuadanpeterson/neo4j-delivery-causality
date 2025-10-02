# Neo4j Delivery Causality Graph

Model multi-hop chains driving delivery failures and visualize them.

## Quickstart
1. `cp .env.example .env` and edit password if desired.
2. Start DB: `docker compose up -d neo4j`
3. Generate data: `python data/synth_generate.py`
4. Load graph:
   - `cypher-shell -u neo4j -p $NEO4J_PASSWORD -f cypher/00_constraints.cypher`
   - `cypher-shell -u neo4j -p $NEO4J_PASSWORD -f cypher/01_load.cypher`
   - `cypher-shell -u neo4j -p $NEO4J_PASSWORD -f cypher/02_indexes.cypher`
5. App: `pip install -r requirements.txt && streamlit run app/streamlit_app.py`

## Queries of interest
See `cypher/10_queries.cypher` for factor summary, chain frequency, and at-risk ranking.

## Notes
- CSVs live-mount into Neo4j `/import`.
- Streamlit renders Sankey, Path Explorer, and Risk board against live graph.
