import os
from neo4j import GraphDatabase
from dotenv import load_dotenv
load_dotenv()

URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
USER = os.getenv("NEO4J_USER", "neo4j")
PWD  = os.getenv("NEO4J_PASSWORD", "letmein")

driver = GraphDatabase.driver(URI, auth=(USER, PWD))

def run_cypher(query, params=None):
    with driver.session() as s:
        res = s.run(query, params or {})
        return [r.data() for r in res]
