# WARP.md - Neo4j Delivery Causality Graph

## Project Overview

**Neo4j Delivery Causality Graph** is a portfolio project demonstrating graph database modeling of multi-hop delivery failure causal chains. It models how Weather → Sort Delays → Capacity Shortages → Rescues → RTS Failures interact in delivery operations, with a Streamlit dashboard for interactive visualization and analysis.

### Purpose
- Showcase Neo4j graph database capabilities for causal relationship modeling
- Demonstrate data pipeline from synthetic generation to visualization
- Provide interview-ready portfolio piece with production-quality code
- Illustrate real-world operations analytics use case

## Architecture & Stack

### Technology Stack
- **Database**: Neo4j 5.20 Enterprise (with APOC plugins)
- **Backend**: Python 3.x
- **Data Generation**: NumPy, Pandas
- **Web Framework**: Streamlit 1.38.0
- **Visualization**: Plotly (Sankey diagrams), PyVis (network graphs)
- **Infrastructure**: Docker Compose
- **Graph Query Language**: Cypher

### Project Structure
```
neo4j-delivery-causality/
├── README.md                    # Quickstart guide
├── WARP.md                      # This file - comprehensive documentation
├── IMPLEMENTATION_STATUS.md     # Living task log
├── .env.example                 # Environment template
├── docker-compose.yml           # Neo4j container configuration
├── requirements.txt             # Python dependencies
├── data/
│   └── synth_generate.py       # Synthetic data generator (60 days)
├── cypher/
│   ├── 00_constraints.cypher   # Uniqueness constraints
│   ├── 01_load.cypher          # CSV import scripts
│   ├── 02_indexes.cypher       # Performance indexes
│   └── 10_queries.cypher       # Analytical queries
├── app/
│   ├── neo4j_client.py         # Neo4j connection wrapper
│   ├── utils.py                # Helper functions
│   └── streamlit_app.py        # Main dashboard
└── notebooks/
    └── feature_export.ipynb    # Jupyter notebook placeholder
```

### Data Model

**Nodes**:
- `Driver`: Delivery drivers with tenure, pace, rescue rate
- `Route`: Daily delivery routes
- `Shift`: Route scheduling with sort delays
- `Delivery`: Delivery outcomes (on-time vs failed)
- `Day`: Calendar days
- `Weather`: Daily weather conditions with storm flags
- `Capacity`: Van availability and staffing
- `Rescue`: Route rescue events

**Relationships**:
- `(:Driver)-[:DRIVEN_BY]->(:Route)`
- `(:Route)-[:SCHEDULED_ON]->(:Shift)-[:OCCURS_ON]->(:Day)`
- `(:Day)-[:HAS_WEATHER]->(:Weather)`
- `(:Day)-[:HAS_CAPACITY]->(:Capacity)`
- `(:Delivery)-[:ON_ROUTE]->(:Route)`
- `(:Route)-[:RESCUED_BY]->(:Rescue)-[:TO_ROUTE]->(:Route)`

## Setup and Deployment

### Prerequisites
- Docker and Docker Compose
- Python 3.8+
- Neo4j cypher-shell (or access Neo4j Browser at :7474)

### Initial Setup

1. **Clone and Navigate**:
   ```bash
   cd neo4j-delivery-causality
   ```

2. **Environment Configuration**:
   ```bash
   cp .env.example .env
   # Edit .env to set NEO4J_PASSWORD if desired
   ```

3. **Start Neo4j**:
   ```bash
   docker compose up -d neo4j
   # Wait ~30 seconds for startup
   docker compose logs neo4j  # Verify startup
   ```

4. **Install Python Dependencies**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

5. **Generate Synthetic Data**:
   ```bash
   python data/synth_generate.py
   # Creates 6 CSV files in ./data/
   ```

6. **Load Graph Database**:
   ```bash
   # Set environment variables
   export NEO4J_PASSWORD=$(grep NEO4J_PASSWORD .env | cut -d '=' -f2)
   
   # Load via cypher-shell
   cypher-shell -u neo4j -p $NEO4J_PASSWORD -f cypher/00_constraints.cypher
   cypher-shell -u neo4j -p $NEO4J_PASSWORD -f cypher/01_load.cypher
   cypher-shell -u neo4j -p $NEO4J_PASSWORD -f cypher/02_indexes.cypher
   
   # Alternative: via Docker exec
   cat cypher/00_constraints.cypher | docker exec -i neo4j cypher-shell -u neo4j -p $NEO4J_PASSWORD
   cat cypher/01_load.cypher | docker exec -i neo4j cypher-shell -u neo4j -p $NEO4J_PASSWORD
   cat cypher/02_indexes.cypher | docker exec -i neo4j cypher-shell -u neo4j -p $NEO4J_PASSWORD
   ```

7. **Launch Dashboard**:
   ```bash
   streamlit run app/streamlit_app.py
   # Opens browser at http://localhost:8501
   ```

## Development Workflow

### Git Workflow & Aliases

This project uses the following git command aliases:
- `ga`: `git add`
- `gc`: `git commit`
- `gst`: `git status`
- `gp`: `git push`
- `gpom`: `git push origin main`
- `gl`: `git pull`
- `git --no-pager diff`: View changes without pager

### Commit Conventions

Use **Conventional Commits** with emojis:
```
<type>(<scope>): <emoji> <subject>

<body>
- bullet point changes
- another change
```

**Types**: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`, `perf`

**Examples**:
```bash
gc -m "feat(data): 🔧 add weather correlation to failure probability

- increase storm impact on RTS failures
- add precipitation threshold for risk scoring"

gc -m "fix(cypher): 🐛 correct date format in load script

- change date parsing to handle ISO format
- add validation for date fields"
```

### Incremental Commits

After each major feature or logical unit:
1. Check status: `gst`
2. Review changes: `git --no-pager diff`
3. Stage files: `ga <files>`
4. Commit with message: `gc -m "..."`

### Code Changes Best Practices

1. **Small, focused commits**: Each commit should represent one logical change
2. **Test before committing**: Verify code works
3. **Security audit**: Run `rg -n "(password|secret|token)" .` before commits
4. **Update docs**: Keep README and WARP.md synchronized with code changes

## Key Features and Capabilities

### Dashboard Components

1. **KPI Cards**:
   - Median precipitation on failure days
   - Average sort delay (minutes)
   - Average driver tenure (weeks)
   - Chain count (storm→delay→rescue→fail)

2. **Sankey Flow Diagram**:
   - Visualizes causal chains from weather conditions to delivery outcomes
   - Bins: Weather (0-2mm, 2-5mm, 5-10mm, 10mm+) → Sort Delay → Capacity → Rescue → Failure

3. **Path Explorer (PyVis)**:
   - Interactive network graph of failure paths
   - Date-selectable to explore specific days
   - Shows relationships between Days, Weather, Capacity, Routes, Rescues

4. **At-Risk Routes Table**:
   - Risk scoring based on:
     - High precipitation (>5mm)
     - Capacity shortage
     - New driver (<6 weeks tenure)
   - Top 20 routes ranked by risk score

### Analytical Queries

Located in `cypher/10_queries.cypher`:

1. **Factor Summary**: Aggregate statistics for failed deliveries
2. **Causal Chain Frequency**: Count of complete storm→delay→rescue→fail chains
3. **At-Risk Routes**: Real-time risk scoring for current day routes

## Security Notes

### Development Environment
- **Ports**: 7474 (HTTP), 7687 (Bolt) - local development only
- **APOC Unrestricted**: Intentionally enabled for local development
- **Neo4j Enterprise**: Demo/development use (check licensing for production)

### Secrets Management
- `.env` file ignored by git (contains NEO4J_PASSWORD)
- Never commit credentials or API keys
- Use environment variables for all secrets
- PROMPT.md ignored to prevent leaking project details

### Production Considerations
If deploying to production:
1. Use secure password generation
2. Enable SSL/TLS for Neo4j connections
3. Implement proper authentication/authorization
4. Review APOC security settings
5. Apply network security (firewall rules, VPC)
6. Regular security updates for dependencies

## Testing and Validation

### Manual Testing Checklist
- [ ] Docker container starts successfully
- [ ] Synthetic data generates 6 CSV files
- [ ] Cypher constraints load without errors
- [ ] CSV data imports completely
- [ ] Indexes created successfully
- [ ] Streamlit dashboard launches
- [ ] KPI cards display values
- [ ] Sankey diagram renders
- [ ] Path explorer shows network graph
- [ ] At-risk routes table populates

### Data Validation
```cypher
// Check node counts
MATCH (n) RETURN labels(n) AS label, count(*) AS count ORDER BY count DESC;

// Verify relationships
MATCH ()-[r]->() RETURN type(r) AS rel_type, count(*) AS count ORDER BY count DESC;

// Sample failed deliveries
MATCH (d:Delivery {rts_on_time: false}) RETURN d LIMIT 5;
```

## Maintenance and Operations

### Common Commands

**Restart Neo4j**:
```bash
docker compose restart neo4j
```

**View Logs**:
```bash
docker compose logs -f neo4j
```

**Access Neo4j Browser**:
```
http://localhost:7474
```

**Regenerate Data**:
```bash
python data/synth_generate.py
# Then reload: cat cypher/01_load.cypher | docker exec -i neo4j cypher-shell -u neo4j -p $NEO4J_PASSWORD
```

**Clean Database**:
```cypher
MATCH (n) DETACH DELETE n;
```

### Troubleshooting

**Issue**: Container won't start
- Check Docker daemon running
- Verify ports 7474/7687 not in use: `lsof -i :7474`
- Check logs: `docker compose logs neo4j`

**Issue**: CSV files not found during load
- Verify volume mount: `docker inspect neo4j | grep Mounts`
- Check CSV files exist: `ls -la data/*.csv`
- Ensure files readable: `chmod 644 data/*.csv`

**Issue**: Streamlit connection error
- Verify Neo4j running: `docker ps`
- Check .env configuration
- Test connection: `cypher-shell -u neo4j -p $NEO4J_PASSWORD`

## Future Enhancements

Tracked in IMPLEMENTATION_STATUS.md:
- [ ] CI/CD pipeline with GitHub Actions
- [ ] Automated testing (pytest for Python, Cypher test queries)
- [ ] Type hints and mypy validation
- [ ] Linting (pylint, black, flake8)
- [ ] Enhanced dashboard features (time-series analysis, predictive modeling)
- [ ] Scheduled data refresh workflows
- [ ] API layer for programmatic access
- [ ] Authentication for dashboard
- [ ] Docker multi-stage builds for optimization

## Resources and References

- [Neo4j Documentation](https://neo4j.com/docs/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [APOC Documentation](https://neo4j.com/labs/apoc/)
- [Cypher Query Language](https://neo4j.com/developer/cypher/)

## License

This is a portfolio project for demonstration purposes.

---

*Last Updated: 2025-10-02*
*Project Version: 1.0.0*
