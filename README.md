# NoSQL Paradigm Performance Analysis For Soccer Project

## 📌 Project Overview

This project evaluates the performance, scalability, and architectural trade-offs of three dominant NoSQL paradigms: **Document (MongoDB)**, **Wide-Column (Cassandra)**, and **Graph (Neo4j)**.

Using a complex, high-dimensional European football dataset (11,000+ players, 23,000+ games), this research focuses on translating normalized relational data into **Aggregate-Oriented** and **Graph-Based** schemas. The study benchmarks 12 distinct analytical workloads (Random Access and Batch queries) to determine the most efficient system for highly interconnected data.

## 🗄️ Dataset & ETL Pipeline

The original dataset originates from Transfermarkt and consists of normalized CSV files (Players, Appearances, Valuations, Clubs, Games, Events).

Custom **Python-based ETL pipelines** were engineered using Pandas to ingest, clean, and denormalize the raw data into system-specific formats:

1. **JSON Arrays:** For MongoDB document embedding.
2. **Direct Python Insertion:** Using the DataStax driver for Cassandra wide-column ingestion and schema setup.
3. **Graph Nodes/Edges:** For Neo4j relationship mapping.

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

---

## 📁 Repository Structure

```sql
/
├── scripts/
│   ├── archive/                                              # Raw normalized dataset (Must be downloaded from Kaggle)
│   ├── export/                                               # Post-ETL transformed data (JSON outputs)
│   ├── transform_data_mongodb.py                             # Python Pandas ETL pipeline for MongoDB
│   └── transform_data_cassandra_python_direct_insertion.py   # Python ETL for Cassandra schema setup & direct data insertion
├── queries/
│   ├── mongo_queries.js                                      # 12 benchmarking queries for MongoDB
│   ├── cassandra_queries.cql                                 # 12 benchmarking queries for Cassandra
│   └── neo4j_queries.cypher                                  # 12 benchmarking queries for Neo4j
└── README.md                                                 # Project documentation and results
```

---

## 🚀 How to Run the Project

### Prerequisites

- Python 3.8+ (`pandas`, `numpy`, `cassandra-driver`)
- Docker (for running database instances locally)
- Database clients (`mongosh`, `cqlsh`, and Neo4j Desktop)

### Step 1: Download the Dataset

Due to GitHub file size limits, the raw CSV files are not included in this repository.

1. Download the dataset from Kaggle: [**Football Data from Transfermarkt**](https://www.kaggle.com/datasets/davidcariboo/player-scores?select=appearances.csv)
2. Extract the files and place the required CSVs (`players.csv`, `appearances.csv`, `player_valuations.csv`, `clubs.csv`, `games.csv`, `game_events.csv`) directly into the `scripts/archive/` directory.

### Step 2: ETL & Database Initialization

**For MongoDB:**

Run the transformation script to generate JSON arrays in the `scripts/export/` folder, then use `mongoimport` to load them into your database:

Bash

`python scripts/transform_data_mongodb.py`

**For Cassandra:**

Start your Cassandra container on port `9042`, then run the direct insertion script (which automatically handles Keyspace, Table creation, and data ingestion):

Bash

`python scripts/transform_data_cassandra_python_direct_insertion.py`

**For neo4j:**

You have to create nodes and relationships and add the original databased into them.

### Step 3: Run Workloads

Navigate to the `queries/` directory. Use the provided `.js`, `.cql`, and `.cypher` files to execute the 12 benchmarked workloads in your respective database clients.
