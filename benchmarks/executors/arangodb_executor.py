import logging
from typing import Any
from ..base import QueryExecutor

# Suppress urllib3 connection pool notifications when running high-concurrency benchmarks
logging.getLogger("urllib3.connectionpool").setLevel(logging.ERROR)
logging.getLogger("urllib3").setLevel(logging.ERROR)

logger = logging.getLogger(__name__)


class ArangoDBQueryExecutor(QueryExecutor):
    """Executes queries using python-arango and AQL."""

    def __init__(self, db: Any, platform_name: str = "ArangoDB"):
        self.db = db
        self.platform_name = platform_name

    def execute_traversal(self, start_id: int, hops: int) -> list:
        if hops == 1:
            query = "FOR v IN 1..1 OUTBOUND @start_vertex cites RETURN v.id"
        elif hops == 2:
            query = "FOR v IN 2..2 OUTBOUND @start_vertex cites RETURN DISTINCT v.id"
        else:  # 3-hop
            query = "FOR v IN 3..3 OUTBOUND @start_vertex cites LIMIT 100 RETURN DISTINCT v.id"

        cursor = self.db.aql.execute(query, bind_vars={'start_vertex': f'papers/{start_id}'})
        return [doc for doc in cursor]

    def execute_point_lookup(self, paper_id: int) -> dict | None:
        query = "FOR p IN papers FILTER p.id == @paper_id RETURN p"
        cursor = self.db.aql.execute(query, bind_vars={'paper_id': paper_id})
        result = [doc for doc in cursor]
        return result[0] if result else None

    def execute_filtered_lookup(self, year: int, category: str, limit: int = 50) -> list[dict]:
        query = "FOR p IN papers FILTER p.year == @year AND p.category == @category LIMIT @limit RETURN p"
        cursor = self.db.aql.execute(query, bind_vars={'year': year, 'category': category, 'limit': limit})
        return [doc for doc in cursor]

    def execute_aggregation_by_category(self) -> list[dict]:
        query = "FOR p IN papers COLLECT category = p.category WITH COUNT INTO cnt SORT cnt DESC RETURN {category: category, cnt: cnt}"
        cursor = self.db.aql.execute(query)
        return [doc for doc in cursor]

    def execute_aggregation_by_year(self) -> list[dict]:
        query = "FOR p IN papers COLLECT year = p.year AGGREGATE avg_citations = AVERAGE(p.citation_count), cnt = LENGTH(p) SORT year RETURN {year: year, avg_citations: avg_citations, cnt: cnt}"
        cursor = self.db.aql.execute(query)
        return [doc for doc in cursor]

    def execute_write(self, source_id: int, target_id: int) -> bool:
        query = "INSERT {_from: @from_vertex, _to: @to_vertex} INTO cites"
        self.db.aql.execute(query, bind_vars={
            'from_vertex': f'papers/{source_id}',
            'to_vertex': f'papers/{target_id}'
        })
        return True

    def close(self) -> None:
        pass
