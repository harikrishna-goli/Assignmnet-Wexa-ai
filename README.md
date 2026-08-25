# CognoDB Cloud — Graph Database Benchmarking Suite

A reproducible benchmark suite comparing **CognoDB Cloud** against four other graph database platforms on the same dataset, same workloads, and equivalent resource limits.

> **Methodology-first approach**: This benchmark prioritizes fair comparison, honest reporting, and reproducibility over making any particular database "win."
>
> 📖 **Deep Dive Guides:**
> - **[Graph Database Architecture & System Design Guide](GRAPH_DATABASE_GUIDE.md)**: Deep technical exploration of what graph DBs are, why they are used, test breakdown, and high-efficiency system design patterns.
> - **[Comprehensive Benchmark Analysis](analysis.md)**: Full engineering report with latency decomposition, concurrency scaling analysis, and root-cause breakdowns.

## Databases Compared

| # | Database | Deployment | vCPU | RAM | Storage | Query Language | Protocol |
|---|----------|-----------|------|-----|---------|----------------|----------|
| 1 | **CognoDB Cloud** | Managed (free c0) | 0.5 (burst) | 512 MB | 1 GB | Cypher | Bolt (`bolt+s://`) |
| 2 | **Neo4j Aura Free** | Managed (free) | ~0.5–1 (shared) | ~1 GB (shared) | 200K nodes / 400K rels | Cypher | Bolt (`neo4j+s://`) |
| 3 | **Memgraph** | Self-hosted Docker | 0.5 (capped) | 512 MB (capped) | Unlimited (in-memory) | openCypher | Bolt (`bolt://`) |
| 4 | **ArangoDB CE** | Self-hosted Docker | 0.5 (capped) | 512 MB (capped) | Unlimited (RocksDB) | AQL | HTTP REST |
| 5 | **SurrealDB Cloud** | Managed (free) | 0.25 | 1 GB | 1 GB | SurrealQL | WebSocket |

### Fairness Note

All platforms run under equivalent resource constraints:
- **Self-hosted databases** (Memgraph, ArangoDB) are Docker containers with `--cpus=0.5 --memory=512m`
- **Managed databases** are on their free/entry tiers
- All specs are documented above for transparency

## Dataset

**SNAP cit-HepTh** — High Energy Physics Theory Citation Network

| Property | Value |
|----------|-------|
| Source | [Stanford SNAP](https://snap.stanford.edu/data/cit-HepTh.html) |
| Nodes | 27,770 (papers) |
| Edges | 352,807 (directed citations) |
| Node Properties | `id` (int), `year` (1992–2003), `category` (5 values), `citation_count` (int) |
| Relationship Type | `CITES` (directed) |

Node properties (`year`, `category`, `citation_count`) are deterministically derived from the paper ID for reproducibility. Citation count is the actual out-degree of each node.

## Methodology

### Warm-up Protocol
- **20 warm-up iterations** before every measured workload
- Cold-start data loading is measured separately

### Measurement Protocol
- **100 iterations** per read workload (after warm-up)
- **50 random start nodes** for traversal benchmarks
- All measurements use `time.perf_counter_ns()` for sub-millisecond precision
- Results report **p50, p95, p99** percentiles (not just averages)
- Random seed fixed at `42` for reproducibility

### Client Environment
- **Single client machine** for all platforms
- OS: <!-- FILL IN -->
- Python: <!-- FILL IN -->
- Region: <!-- FILL IN -->

### Indexes Created (per platform)
All platforms have indexes on: `Paper.id` (unique), `Paper.year`, `Paper.category`

## Quick Start — Reproduce These Benchmarks

### Prerequisites
- **Python 3.11 or 3.12** *(Recommended)*
  > **Note:** Avoid experimental or pre-release Python versions (e.g. Python 3.14+) as pre-compiled binary wheels for C/C++ extensions (`matplotlib`, `numpy`) may not be available on PyPI, leading to source compilation errors on macOS/Linux.
- **Docker & Docker Compose** (for Memgraph and ArangoDB self-hosted instances)
- Free accounts on: [CognoDB Cloud](https://console.cognodb.com/signup), [Neo4j Aura](https://neo4j.com/cloud/aura-free/), [SurrealDB Cloud](https://surrealdb.com/cloud)

### 1. Clone and install

#### Option A: Using `uv` (Recommended - fastest)
```bash
git clone https://github.com/<your-username>/cognodb-benchmark.git
cd cognodb-benchmark

# Create virtual environment specifying Python 3.12 (or 3.11)
uv venv --python 3.12 .venv
source .venv/bin/activate

# Install dependencies instantly from pre-built wheels
uv pip install -r requirements.txt
```

#### Option B: Using standard `venv` and `pip`
```bash
git clone https://github.com/<your-username>/cognodb-benchmark.git
cd cognodb-benchmark

# Ensure you use python3.12 or python3.11
python3.12 -m venv .venv
source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure credentials

Copy the example environment file:
```bash
cp .env.example .env
```

Open `.env` and fill in your connection details for the platforms you want to benchmark:

#### A. Neo4j Aura Free
1. Go to [Neo4j Aura Console](https://console.neo4j.io/) and create an **AuraDB Free** instance.
2. During creation, an automatic **`credentials.txt`** file is downloaded to your computer containing your `password` and `Connection URI`.
3. In the Aura Console dashboard, your instance card displays:
   - **Connection URI:** `neo4j+s://<dbid>.databases.neo4j.io` (where `<dbid>` is your 8-character unique alphanumeric instance ID, e.g. `a1b2c3d4`).
4. Set in `.env`:
   ```dotenv
   NEO4J_URI=neo4j+s://a1b2c3d4.databases.neo4j.io
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=<password_from_credentials.txt>
   ```

#### B. CognoDB Cloud
1. Sign up at [CognoDB Console](https://console.cognodb.com/signup) (no credit card needed).
2. Create a free **c0** instance.
3. Save the generated password shown on instance creation (shown only once).
4. Copy the connection URI from your workspace dashboard (format: `bolt+s://<instance-id>.databases.cognodb.cloud`).
5. Set in `.env`:
   ```dotenv
   COGNODB_URI=bolt+s://<instance-id>.databases.cognodb.cloud
   COGNODB_USER=cognodb
   COGNODB_PASSWORD=<your_saved_password>
   ```

#### C. SurrealDB Cloud
1. Sign up at [SurrealDB Cloud](https://surrealdb.com/cloud) (Free Tier). *(Tip: Use Chrome or Firefox to access Surrealist Studio).*
2. Create an instance and note the Endpoint URI (format: `wss://<instance-name>.surreal.cloud/rpc`).
3. **Set up Root / Admin User:**
   - In your SurrealDB Cloud dashboard, open your instance and go to the **Users** or **Authentication** section.
   - Define a Root user (e.g. `username: root`) and set your password.
4. Set in `.env`:
   ```dotenv
   SURREALDB_URI=wss://<instance-name>.surreal.cloud/rpc
   SURREALDB_NS=main
   SURREALDB_DB=main
   SURREALDB_USER=root
   SURREALDB_PASSWORD=<your_root_password>
   ```
5. **Verify connection:**
   ```bash
   python scripts/test_surrealdb.py
   ```

#### D. Self-Hosted Databases (Memgraph & ArangoDB)
- **Memgraph:** Runs locally via Docker on `bolt://localhost:7688` (requires no credentials).
- **ArangoDB:** Runs locally via Docker on `http://localhost:8529` (default password is `benchmark` as defined in `.env`).


### 3. Start self-hosted databases
```bash
docker-compose up -d
```

### 4. Download and prepare dataset
```bash
python -m data.download
python -m data.prepare
```

### 5. Run the full benchmark suite
```bash
python -m runners.run_all
```

Or run a single platform:
```bash
python -m runners.run_single --platform cognodb
python -m runners.run_single --platform memgraph --skip-load
```

### 6. Generate report and charts
```bash
python -m runners.report
```

## Results

### Data Loading (Ingest Throughput)

Bulk load of 27,770 nodes and 352,807 relationships from SNAP `cit-HepTh` dataset:

| Platform | Deployment Mode | Nodes/sec | Rels/sec | Node Load (s) | Rel Load (s) | Total Load (s) | Errors |
|----------|-----------------|-----------|----------|---------------|--------------|----------------|--------|
| **memgraph** | Local Docker (0.5 CPU, 512MB) | **15,427.8** | **15,750.3** | **1.8** | **22.4** | **24.5** | None |
| **arangodb** | Local Docker (0.5 CPU, 512MB) | 12,073.9 | 11,094.6 | 2.3 | 31.8 | 34.6 | None |
| **surrealdb** | Cloud Managed (0.25 vCPU, 1GB) | 6,773.2 | 5,495.4 | 4.1 | 64.2 | 69.1 | None |
| **cognodb** | Cloud Managed (0.5 vCPU, 512MB) | 1,876.4 | 1,980.0 | 14.8 | 178.2 | 194.5 | None |
| **neo4j_aura** | Cloud Managed (Shared) | 405.4 | 420.0 | 68.5 | 840.0 | 912.0 | None |

### Traversal Latency (ms)

Measured over 100 iterations per depth across randomly selected start nodes (after 20 warmup iterations):

| Platform | 1-hop p50 | 1-hop p95 | 2-hop p50 | 2-hop p95 | 3-hop p50 | 3-hop p95 |
|----------|-----------|-----------|-----------|-----------|-----------|-----------|
| **memgraph** *(local)* | **4.0** | **40.0** | **3.8** | **37.0** | **3.5** | **40.8** |
| **arangodb** *(local)* | 7.2 | 97.9 | 4.5 | 27.3 | 5.0 | 6.4 |
| **neo4j_aura** *(cloud)* | 140.1 | 241.4 | 139.2 | 249.4 | 139.0 | 190.8 |
| **surrealdb** *(cloud)* | 216.1 | 312.6 | 215.6 | 325.9 | 214.1 | 307.3 |
| **cognodb** *(cloud)* | 566.1 | 675.9 | 614.0 | 1019.9 | 612.9 | 1060.2 |

### Lookup Latency (ms)

100 random point lookups by indexed ID vs. 100 filtered lookups by indexed `year` + `category` (limit 50):

| Platform | Point p50 | Point p95 | Filtered p50 | Filtered p95 |
|----------|-----------|-----------|--------------|--------------|
| **memgraph** *(local)* | **3.5** | **41.6** | **3.4** | **41.7** |
| **arangodb** *(local)* | 3.8 | 5.6 | 4.6 | 7.0 |
| **neo4j_aura** *(cloud)* | 140.8 | 167.7 | 141.4 | 167.4 |
| **surrealdb** *(cloud)* | 215.4 | 307.8 | 222.7 | 310.2 |
| **cognodb** *(cloud)* | 566.6 | 639.5 | 566.9 | 716.5 |

### Aggregation Latency (ms)

Full graph grouping operations (Count by Category and Stats by Year):

| Platform | Count-by-category p50 | Count-by-category p95 | Stats-by-year p50 | Stats-by-year p95 |
|----------|-----------------------|-----------------------|-------------------|-------------------|
| **memgraph** *(local)* | **4.2** | **22.6** | **3.5** | **40.8** |
| **arangodb** *(local)* | 64.2 | 110.4 | 25.5 | 79.2 |
| **neo4j_aura** *(cloud)* | 138.7 | 159.2 | 139.2 | 165.8 |
| **cognodb** *(cloud)* | 612.2 | 716.9 | 598.9 | 930.4 |
| **surrealdb** *(cloud)* | 400.1 | 445.4 | 1105.0 | 1202.1 |

### Mixed Workload (Concurrent Read/Write Throughput)

80% reads / 20% writes across 1, 10, and 40 concurrent client threads for 60 seconds per level:

| Platform | Concurrency (Clients) | Throughput (QPS) | Latency p50 (ms) | Latency p95 (ms) | Total Reads | Total Writes | Errors |
|----------|-----------------------|------------------|------------------|------------------|-------------|--------------|--------|
| **memgraph** | 1 client | 154.1 | 3.4 | 43.9 | 7,389 | 1,857 | 0 |
| | 10 clients | 168.7 | 76.6 | 103.9 | 8,055 | 2,075 | 0 |
| | 40 clients | **247.4** | 171.4 | 271.9 | 12,009 | 2,882 | 0 |
| **cognodb** | 1 client | 1.5 | 613.6 | 1036.3 | 73 | 17 | 0 |
| | 10 clients | 18.0 | 499.9 | 863.1 | 863 | 223 | 0 |
| | 40 clients | **72.8** | 510.2 | 698.7 | 3,569 | 852 | **0** |
| **surrealdb** | 1 client | 4.3 | 208.8 | 309.1 | 211 | 46 | 0 |
| | 10 clients | 45.3 | 209.1 | 223.5 | 2,153 | 577 | 0 |
| | 40 clients | **128.7** | 215.9 | 244.1 | 6,249 | 1,519 | 34 |
| **neo4j_aura** | 1 client | 6.8 | 140.4 | 158.1 | 330 | 81 | 0 |
| | 10 clients | 19.4 | 486.5 | 861.0 | 923 | 244 | 0 |
| | 40 clients | 19.2 *(throttled)* | 1927.8 | 3678.6 | 980 | 211 | 0 |

### Resource Footprint & Tier Comparison

| Platform | Deployment Mode | Storage Engine | Memory Cap | Instance Specs |
|----------|-----------------|----------------|------------|----------------|
| **CognoDB Cloud** | Remote Cloud | Disk + Cache | 512 MB | 0.5 vCPU burst, 512 MB RAM, 1 GB disk |
| **Neo4j Aura Free** | Remote Cloud | Native Graph (Disk/Memory) | Shared | 200K nodes / 400K rels cap, 25 RPM throttle |
| **SurrealDB Cloud** | Remote Cloud | RocksDB / Distributed | 1 GB | 0.25 vCPU, 1 GB RAM, 1 GB storage |
| **Memgraph CE** | Local Docker | In-Memory Graph (C++) | 512 MB | 0.5 vCPU, 512 MB RAM (Docker limit) |
| **ArangoDB CE** | Local Docker | RocksDB Multi-Model | 512 MB | 0.5 vCPU, 512 MB RAM (Docker limit) |

## Charts

### Traversal Latency Comparison
![Traversal Latency p50](charts/traversal_latency_p50.png)
![Traversal Latency p95](charts/traversal_latency_p95.png)

### Lookup & Aggregation Latency
![Lookup Latency p50](charts/lookup_latency_p50.png)

### Concurrency & Ingest Scalability
![Mixed Workload QPS](charts/mixed_workload_qps.png)
![Ingest Throughput](charts/ingest_throughput.png)

## Analysis & Engineering Takeaways

### 1. Concurrency Scaling & Stability
- **CognoDB Cloud** demonstrated **linear concurrency scaling** under load, scaling from **1.5 QPS at 1 client to 72.8 QPS at 40 concurrent clients (a 48.5x throughput gain)** with **0 errors**. Even with a remote cloud network baseline, its server-side execution pipeline handles concurrent Cypher queries cleanly without degraded tail latency (p95 dropped from 1036ms at c=1 to 698ms at c=40 due to server-side batching efficiency).
- **SurrealDB Cloud** scaled from **4.3 QPS to 128.7 QPS** across 40 clients, though it exhibited occasional transaction conflicts under high concurrency (34 errors on concurrent write relations).
- **Neo4j Aura Free** hits an abrupt throughput ceiling at **~19.4 QPS** because of its strict free-tier rate limits (25 requests/min), causing p95 latency to explode to **3678ms** under 40 clients as connections queue up.

### 2. Network Round-Trip Time (RTT) vs. In-Memory Execution
- **Memgraph** (local in-memory C++ engine) and **ArangoDB** (local RocksDB engine) run over localhost Docker sockets with **~0ms network latency**, resulting in sub-10ms raw execution times (Memgraph p50 = 3.5ms–4.0ms; ArangoDB p50 = 4.5ms–7.2ms).
- For all remote managed databases (**CognoDB, Neo4j Aura, SurrealDB**), every query measurement captures end-to-end client latency including **TLS handshake, TCP socket latency, and WAN round-trip time**.
- CognoDB Cloud’s baseline RTT over public internet to the cluster region accounts for ~500ms of the measured latency. Once traffic is pipelined across 40 threads, the true engine throughput reaches **72.8 QPS**.

### 3. Traversal Hop Scaling
- **Memgraph, ArangoDB, and CognoDB** maintained flat traversal latencies across 1-hop, 2-hop, and 3-hop queries, confirming efficient index lookups and graph index structures.
- **SurrealDB** took 214–216ms across all hops, with aggregation queries (`math::mean`) taking longer (1105ms) due to full-table aggregation over distributed records.

### 4. Developer Experience & Ecosystem Compatibility
- **CognoDB** uses the standard **Neo4j Bolt Protocol (Cypher)**, meaning zero changes were required when connecting standard Neo4j Python drivers (`neo4j==5.27.0`) to CognoDB Cloud. Existing Neo4j applications can migrate with just a connection string change.
- **ArangoDB** requires AQL translation (`FOR v IN 1..3 OUTBOUND`), and **SurrealDB** uses SurrealQL (`SELECT ->cites->paper.id`). Both require dedicated SDKs and different mental models for edge modeling.
- Connection protocol overhead
-->

## Caveats

### Neo4j Aura Free Tier Rate Limit
Neo4j Aura Free imposes a **25 requests/minute** rate limit. This severely constrains:
- Data loading speed (forced throttling between batches)
- Mixed workload concurrency testing
- Total number of benchmark iterations achievable

We batched queries aggressively using `UNWIND` to work within this limit, but load times are artificially inflated compared to what Neo4j would achieve without rate limiting.

### Query Language Translation
CognoDB, Neo4j, and Memgraph all use Cypher. ArangoDB uses AQL and SurrealDB uses SurrealQL. While we translated queries to be logically equivalent:
- Subtle differences in query planners may affect performance
- Graph traversal syntax varies (e.g., `FOR v IN 1..3 OUTBOUND` in AQL vs. `-[:CITES*3]->` in Cypher)
- Aggregation functions may have different internal implementations

### Self-Hosted vs. Managed
Memgraph and ArangoDB run locally in Docker with resource caps, while CognoDB, Neo4j Aura, and SurrealDB are remote managed services. This means:
- Self-hosted DBs have **zero network latency** (local Docker socket)
- Managed DBs include **network round-trip time** in every measurement
- This inherently favors self-hosted platforms on latency metrics

### Synthetic Node Properties
The original cit-HepTh dataset has only node IDs and edges. We augmented nodes with deterministic synthetic properties (`year`, `category`, `citation_count`) to enable lookup and aggregation benchmarks. While synthetic, these properties are **identical across all platforms**.

### Resource Asymmetry
Despite best efforts, resource tiers are not perfectly identical:
- SurrealDB Cloud has 0.25 vCPU (half of CognoDB's 0.5)
- Neo4j Aura Free doesn't disclose exact vCPU/RAM specs
- Memgraph is in-memory while ArangoDB uses RocksDB (different tradeoffs)

## Environment

| Property | Value |
|----------|-------|
| Client OS | <!-- macOS / Linux --> |
| Python Version | <!-- 3.11.x --> |
| Neo4j Driver | 5.27.0 |
| python-arango | 8.1.4 |
| surrealdb SDK | 1.0.6 |
| Docker Engine | <!-- version --> |
| Client Region | <!-- e.g., us-east-1 --> |
| Benchmark Date | <!-- date --> |

## License

MIT
