# NoSQL Paradigm Performance Analysis For Soccer Project

## 📌 Project Overview

This project evaluates the performance, scalability, and architectural trade-offs of three dominant NoSQL paradigms: **Document (MongoDB)**, **Wide-Column (Cassandra)**, and **Graph (Neo4j)**.

Using a complex, high-dimensional European football dataset (11,000+ players, 23,000+ games), this research focuses on translating normalized relational data into **Aggregate-Oriented** and **Graph-Based** schemas. The study benchmarks 12 distinct analytical workloads (Random Access and Batch queries) to determine the most efficient system for highly interconnected data.

## 🗄️ Dataset & ETL Pipeline

The original dataset consists of 9 normalized CSV files (Players, Appearances, Valuations, Clubs, Games, Events).

A custom **Python-based ETL pipeline** (`transform_data.py`) was engineered using Pandas to ingest, clean, and denormalize the raw data into:

1. **JSON Arrays:** For MongoDB document embedding.
2. **CQL Batches:** For Cassandra wide-column ingestion.
3. **Graph Nodes/Edges:** For Neo4j `LOAD CSV` relationship mapping.

## 🏗️ Architectural Design & Implementation

### 1. Document Model (MongoDB)

- **Strategy:** Denormalized data into four major aggregates: `Players`, `Games`, `Clubs`, and `Stadiums`. Heavily utilized sub-documents (e.g., embedding `game_events` inside `Games`).
- **Optimization:** Implemented hashed sharding and local ordered indexes based on calculated Super-Identifiers (e.g., `{ position, player_id }`).

### 2. Wide-Column Model (Cassandra)

- **Strategy:** Designed query-first tables with complex `SET<FROZEN<MAP<TEXT,TEXT>>>` structures to handle nested lists.
- **Optimization:** Carefully selected Partition Keys (e.g., `referee` for Games, `last_season` for Clubs) to minimize "Scatter-Gather" anti-patterns. Deployed secondary indexes for filtering.

### 3. Graph Model (Neo4j)

- **Strategy:** Discarded aggregate boundaries in favor of native multi-hop relationships.
- **Nodes:** `Player`, `Player_Valuation`, `Club`, `Game`, `Game_Events`
- **Relationships:** `[:PLAYS_FOR]`, `[:PLAYS_IN]`, `[:HAS_VALUATION]`, `[:BELONGS_TO]`

## 📊 Benchmarking & Results

The systems were tested against 12 multidimensional queries ranging from simple key-lookups to complex multi-hop aggregations. Efficiency was strictly defined by the system's ability to utilize its Partition Key/Indexes without requiring full cluster scans or excessive application-layer filtering.

| **Database System** | **Paradigm** | **Query Efficiency** | **Critical Constraint Identified** |
| --- | --- | --- | --- |
| **Neo4j** | Graph | **100% (12/12)** | None. Native graph traversal provided constant-time access for multi-hop joins. |
| **MongoDB** | Document | **83% (10/12)** | Highly efficient for single-aggregate data, but struggled with cross-aggregate range queries (e.g., Q5, Q11). |
| **Cassandra** | Wide-Column | **83% (10/12)** | Severe "Scatter-Gather" costs when queries did not perfectly align with the predefined Partition Key. |

## 🏆 Final Conclusion

While MongoDB and Cassandra excel in specific, predictable aggregate-centric use cases, **Neo4j proved definitively superior** for this domain. Football analytics—much like social networks or biological neural systems—is fundamentally about the *relationships* between entities (e.g., Player → Club → Game → Event). Neo4j eliminated the need for forced denormalization trade-offs, allowing 100% of the workload to execute efficiently.

## 📁 Repository Structure

```sql
/
├── Archive/                   # Raw normalized dataset (Initial CSV files)
├── Export/                    # Post-ETL transformed data (JSON/CSV outputs)
├── scripts/
│   ├── transform_data.py      # Python Pandas ETL pipeline
│   ├── mongodb_setup.js       # MongoDB schema, sharding & index configurations
│   ├── cassandra_setup.cql    # Cassandra keyspace, table & index creation
│   └── neo4j_setup.cypher     # Neo4j node and relationship mapping
├── queries/
│   ├── mongo_queries.js       # 12 benchmarking queries for MongoDB
│   ├── cassandra_queries.cql  # 12 benchmarking queries for Cassandra
│   └── neo4j_queries.cypher   # 12 benchmarking queries for Neo4j
└── README.md                  # Project documentation and results`
```

---

## 🚀 How to Run the Project

### Prerequisites

- Python 3.8+ (Pandas, Numpy)
- Docker (for running database instances)
- MongoDB Shell (`mongosh`), `cqlsh`, and Neo4j Desktop.

### Step 1: Data Transformation

Place the raw CSV files in the `Archive/` folder and run the ETL script:

Bash

`python scripts/transform_data.py`

*This will generate the transformed JSON and CSV files in the `Export/` directory.*

### Step 2: Database Initialization

Start the respective Docker containers and execute the setup scripts found in the `/scripts` directory to create schemas, partition keys, and indexes.

- **MongoDB:** `mongosh < scripts/mongodb_setup.js`
- **Cassandra:** `cqlsh -f scripts/cassandra_setup.cql`
- **Neo4j:** Execute the Cypher commands in `scripts/neo4j_setup.cypher` via Neo4j Browser.

### Step 3: Run Workloads

Execute the 12 queries located in the `/queries` folder for each respective database to verify the benchmarking results.
