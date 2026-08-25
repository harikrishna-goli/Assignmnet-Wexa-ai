"""SurrealQL synchronous thread-safe query executor for SurrealDB."""

import logging
import os
import threading
from typing import Any
from surrealdb import Surreal
from ..base import QueryExecutor

logger = logging.getLogger(__name__)


class SurrealDBQueryExecutor(QueryExecutor):
    """Thread-safe SurrealDB Query Executor using per-thread synchronous Surreal clients."""

    def __init__(
        self,
        uri: str,
        namespace: str = "main",
        database: str = "main",
        user: str = "root",
        password: str = "",
        platform_name: str = "SurrealDB",
    ):
        if uri.startswith("ws") and not uri.endswith("/rpc"):
            uri = uri.rstrip("/") + "/rpc"

        self.uri = uri.strip().strip('"\'')
        self.namespace = namespace.strip().strip('"\'')
        self.database = database.strip().strip('"\'')
        self.user = user.strip().strip('"\'')
        self.password = password.strip().strip('"\'')
        self.platform_name = platform_name
        self._local = threading.local()
        self._all_clients = []
        self._lock = threading.Lock()

        # Connect once to verify credentials
        self._get_client()

    def _get_client(self) -> Surreal:
        """Get or create thread-local SurrealDB client."""
        if not hasattr(self._local, "client") or self._local.client is None:
            client = Surreal(self.uri)
            client.signin({"username": self.user, "password": self.password})
            client.use(self.namespace, self.database)
            self._local.client = client
            with self._lock:
                self._all_clients.append(client)
        return self._local.client

    def _run_query(self, query: str, bind_vars: dict | None = None) -> list:
        """Execute a SurrealQL query synchronously."""
        client = self._get_client()
        result = client.query(query, bind_vars or {})

        # Normalize SurrealDB response formats
        if isinstance(result, list):
            items = []
            for entry in result:
                if isinstance(entry, dict) and "result" in entry:
                    r = entry["result"]
                    if isinstance(r, list):
                        items.extend(r)
                    elif r is not None:
                        items.append(r)
                elif isinstance(entry, dict):
                    items.append(entry)
            return items
        return [result] if result else []

    def execute_traversal(self, start_id: int, hops: int) -> list:
        if hops == 1:
            query = "SELECT ->cites->paper.id AS id FROM type::record('paper', $start_id);"
        elif hops == 2:
            query = "SELECT ->cites->paper->cites->paper.id AS id FROM type::record('paper', $start_id);"
        else:  # 3-hop
            query = "SELECT ->cites->paper->cites->paper->cites->paper.id AS id FROM type::record('paper', $start_id) LIMIT 100;"

        raw = self._run_query(query, {"start_id": int(start_id)})
        results = []
        for item in raw:
            if isinstance(item, dict) and "id" in item:
                val = item["id"]
                if isinstance(val, list):
                    results.extend(val)
                else:
                    results.append(val)
        return results

    def execute_point_lookup(self, paper_id: int) -> dict | None:
        query = "SELECT * FROM type::record('paper', $paper_id);"
        raw = self._run_query(query, {"paper_id": int(paper_id)})
        return raw[0] if raw else None

    def execute_filtered_lookup(self, year: int, category: str, limit: int = 50) -> list[dict]:
        query = "SELECT * FROM paper WHERE year = $year AND category = $category LIMIT $limit;"
        return self._run_query(query, {"year": int(year), "category": str(category), "limit": int(limit)})

    def execute_aggregation_by_category(self) -> list[dict]:
        query = "SELECT category, count() AS cnt FROM paper GROUP BY category ORDER BY cnt DESC;"
        return self._run_query(query)

    def execute_aggregation_by_year(self) -> list[dict]:
        query = "SELECT year, math::mean(citation_count) AS avg_citations, count() AS cnt FROM paper GROUP BY year ORDER BY year;"
        return self._run_query(query)

    def execute_write(self, source_id: int, target_id: int) -> bool:
        src = int(source_id)
        tgt = int(target_id)
        query = f"RELATE paper:{src}->cites->paper:{tgt};"
        self._run_query(query)
        return True

    def close(self) -> None:
        with self._lock:
            for client in self._all_clients:
                try:
                    client.close()
                except Exception:
                    pass
            self._all_clients.clear()
