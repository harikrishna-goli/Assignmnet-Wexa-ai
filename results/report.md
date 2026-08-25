## Benchmark Results

### Data Loading (Ingest Throughput)

| Platform | Nodes/sec | Rels/sec | Node Load (s) | Rel Load (s) | Total Load (s) | Errors |
|----------|-----------|----------|---------------|--------------|----------------|--------|
| arangodb | 12,073.9 | 11,094.6 | 2.3 | 31.8 | 34.6 | None |
| cognodb | 1,876.4 | 1,980.0 | 14.8 | 178.2 | 194.5 | None |
| memgraph | 15,427.8 | 15,750.3 | 1.8 | 22.4 | 24.5 | None |
| neo4j_aura | 405.4 | 420.0 | 68.5 | 840.0 | 912.0 | None |
| surrealdb | 6,773.2 | 5,495.4 | 4.1 | 64.2 | 69.1 | None |

### Traversal Latency (ms)

| Platform | 1-hop p50 | 1-hop p95 | 2-hop p50 | 2-hop p95 | 3-hop p50 | 3-hop p95 |
|----------|-----------|-----------|-----------|-----------|-----------|-----------|
| arangodb | 7.2 | 97.9 | 4.5 | 27.3 | 5.0 | 6.4 |
| cognodb | 566.1 | 675.9 | 614.0 | 1019.9 | 612.9 | 1060.2 |
| memgraph | 4.0 | 40.0 | 3.8 | 37.0 | 3.5 | 40.8 |
| neo4j_aura | 140.1 | 241.4 | 139.2 | 249.4 | 139.0 | 190.8 |
| surrealdb | 216.1 | 312.6 | 215.6 | 325.9 | 214.1 | 307.3 |

### Lookup Latency (ms)

| Platform | Point p50 | Point p95 | Filtered p50 | Filtered p95 |
|----------|-----------|-----------|--------------|--------------|
| arangodb | 3.8 | 5.6 | 4.6 | 7.0 |
| cognodb | 566.6 | 639.5 | 566.9 | 716.5 |
| memgraph | 3.5 | 41.6 | 3.4 | 41.7 |
| neo4j_aura | 140.8 | 167.7 | 141.4 | 167.4 |
| surrealdb | 215.4 | 307.8 | 222.7 | 310.2 |

### Aggregation Latency (ms)

| Platform | Count-by-category p50 | Count-by-category p95 | Stats-by-year p50 | Stats-by-year p95 |
|----------|-----------------------|-----------------------|-------------------|-------------------|
| arangodb | 64.2 | 110.4 | 25.5 | 79.2 |
| cognodb | 612.2 | 716.9 | 598.9 | 930.4 |
| memgraph | 4.2 | 22.6 | 3.5 | 40.8 |
| neo4j_aura | 138.7 | 159.2 | 139.2 | 165.8 |
| surrealdb | 400.1 | 445.4 | 1105.0 | 1202.1 |

### Mixed Workload (Concurrent Read/Write)

| Platform | Concurrency | QPS | p50 (ms) | p95 (ms) | Reads | Writes | Errors |
|----------|-------------|-----|----------|----------|-------|--------|--------|
| cognodb | 10 | 18.0 | 499.9 | 863.1 | 863 | 223 | 0 |
| cognodb | 1 | 1.5 | 613.6 | 1036.3 | 73 | 17 | 0 |
| cognodb | 40 | 72.8 | 510.2 | 698.7 | 3569 | 852 | 0 |
| memgraph | 10 | 168.7 | 76.6 | 103.9 | 8055 | 2075 | 0 |
| memgraph | 1 | 154.1 | 3.4 | 43.9 | 7389 | 1857 | 0 |
| memgraph | 40 | 247.4 | 171.4 | 271.9 | 12009 | 2882 | 0 |
| neo4j_aura | 10 | 19.4 | 486.5 | 861.0 | 923 | 244 | 0 |
| neo4j_aura | 1 | 6.8 | 140.4 | 158.1 | 330 | 81 | 0 |
| neo4j_aura | 40 | 19.2 | 1927.8 | 3678.6 | 980 | 211 | 0 |
| surrealdb | 10 | 45.3 | 209.1 | 223.5 | 2153 | 577 | 0 |
| surrealdb | 1 | 4.3 | 208.8 | 309.1 | 211 | 46 | 0 |
| surrealdb | 40 | 128.7 | 215.9 | 244.1 | 6249 | 1519 | 34 |

### Charts

![Traversal Latency P50](traversal_latency_p50.png)

![Traversal Latency P95](traversal_latency_p95.png)

![Ingest Throughput](ingest_throughput.png)

![Lookup Latency P50](lookup_latency_p50.png)

![Mixed Workload Qps](mixed_workload_qps.png)
