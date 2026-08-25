import logging
from typing import Any
from ..base import QueryExecutor

# Suppress noisy driver notification warnings
logging.getLogger("neo4j.notifications").setLevel(logging.ERROR)
logging.getLogger("neo4j").setLevel(logging.WARNING)


class BoltQueryExecutor(QueryExecutor):
    """Executes queries using the Neo4j Bolt driver."""
    
    def __init__(self, driver: Any, platform_name: str):
        self.driver = driver
        self.platform_name = platform_name
    
    def execute_traversal(self, start_id: int, hops: int) -> list:
        if hops == 1:
            query = "MATCH (p:Paper {id: $start_id})-[:CITES]->(cited) RETURN cited.id AS id"
        elif hops == 2:
            query = "MATCH (p:Paper {id: $start_id})-[:CITES]->()-[:CITES]->(c2) RETURN DISTINCT c2.id AS id"
        else:  # 3-hop
            query = "MATCH (p:Paper {id: $start_id})-[:CITES*3]->(target) RETURN DISTINCT target.id AS id LIMIT 100"
        records, _, _ = self.driver.execute_query(query, start_id=start_id)
        return [r['id'] for r in records]
    
    def execute_point_lookup(self, paper_id: int) -> dict | None:
        query = "MATCH (p:Paper {id: $paper_id}) RETURN p.id AS id, p.year AS year, p.category AS category, p.citation_count AS citation_count"
        records, _, _ = self.driver.execute_query(query, paper_id=paper_id)
        return dict(records[0]) if records else None
    
    def execute_filtered_lookup(self, year: int, category: str, limit: int = 50) -> list[dict]:
        query = "MATCH (p:Paper) WHERE p.year = $year AND p.category = $category RETURN p.id AS id, p.year AS year, p.category AS category LIMIT $limit"
        records, _, _ = self.driver.execute_query(query, year=year, category=category, limit=limit)
        return [dict(r) for r in records]
    
    def execute_aggregation_by_category(self) -> list[dict]:
        query = "MATCH (p:Paper) RETURN p.category AS category, count(p) AS cnt ORDER BY cnt DESC"
        records, _, _ = self.driver.execute_query(query)
        return [dict(r) for r in records]
    
    def execute_aggregation_by_year(self) -> list[dict]:
        query = "MATCH (p:Paper) RETURN p.year AS year, avg(p.citation_count) AS avg_citations, count(p) AS cnt ORDER BY year"
        records, _, _ = self.driver.execute_query(query)
        return [dict(r) for r in records]
    
    def execute_write(self, source_id: int, target_id: int) -> bool:
        query = "MATCH (a:Paper {id: $source_id}), (b:Paper {id: $target_id}) CREATE (a)-[:CITES]->(b)"
        self.driver.execute_query(query, source_id=source_id, target_id=target_id)
        return True
    
    def close(self) -> None:
        self.driver.close()
