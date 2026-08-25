"""SurrealDB synchronous data loader with bulk array inserts and connection retry."""

import os
import time
import logging
from typing import Any
from pathlib import Path
from dotenv import load_dotenv
from surrealdb import Surreal

from .base import BaseLoader, LoadResult

logger = logging.getLogger(__name__)


class SurrealDBLoader(BaseLoader):
    """Data loader for SurrealDB using high-throughput bulk array inserts."""

    def __init__(self, platform_name: str = 'surrealdb', batch_size: int = 1000):
        super().__init__(platform_name, batch_size)
        self.db = None
        self._uri = None
        self._user = None
        self._password = None
        self._ns = None
        self._db_name = None

    def connect(self) -> None:
        """Connect and authenticate to SurrealDB."""
        load_dotenv()
        self._uri = os.environ.get("SURREALDB_URI", "ws://localhost:8000/rpc").strip().strip('"\'')
        self._user = os.environ.get("SURREALDB_USER", "root").strip().strip('"\'')
        self._password = os.environ.get("SURREALDB_PASSWORD", "").strip().strip('"\'')
        self._ns = os.environ.get("SURREALDB_NS", "main").strip().strip('"\'')
        self._db_name = os.environ.get("SURREALDB_DB", "main").strip().strip('"\'')

        if self._uri.startswith("ws") and not self._uri.endswith("/rpc"):
            self._uri = self._uri.rstrip("/") + "/rpc"

        self.db = Surreal(self._uri)
        self.db.signin({"username": self._user, "password": self._password})
        self.db.use(self._ns, self._db_name)
        logger.info(f"[{self.platform_name}] Connected to SurrealDB at {self._uri} (ns={self._ns}, db={self._db_name})")

    def close(self) -> None:
        """Close the database connection."""
        if self.db:
            try:
                self.db.close()
            except Exception:
                pass

    def _execute_with_retry(self, query: str, max_retries: int = 3) -> Any:
        """Execute a query with automatic reconnect on connection drops."""
        for attempt in range(max_retries):
            try:
                return self.db.query(query)
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                logger.warning(f"[{self.platform_name}] Query error on attempt {attempt+1}, reconnecting in 2s: {e}")
                time.sleep(2)
                try:
                    self.connect()
                except Exception as ce:
                    logger.warning(f"[{self.platform_name}] Reconnection failed: {ce}")

    def create_schema(self) -> None:
        """Create schema definitions."""
        try:
            self._execute_with_retry("""
                DEFINE TABLE paper SCHEMAFULL;
                DEFINE FIELD id ON paper TYPE record<paper>;
                DEFINE FIELD paper_id ON paper TYPE int;
                DEFINE FIELD year ON paper TYPE int;
                DEFINE FIELD category ON paper TYPE string;
                DEFINE FIELD citation_count ON paper TYPE int;
                DEFINE TABLE cites SCHEMAFULL TYPE RELATION IN paper OUT paper;
            """)
            logger.info(f"[{self.platform_name}] Created schema")
        except Exception as e:
            logger.warning(f"[{self.platform_name}] Notice creating schema: {e}")

    def create_indexes(self) -> None:
        """Create indexes."""
        try:
            self._execute_with_retry("""
                DEFINE INDEX idx_paper_id ON paper FIELDS paper_id UNIQUE;
                DEFINE INDEX idx_year ON paper FIELDS year;
                DEFINE INDEX idx_category ON paper FIELDS category;
            """)
            logger.info(f"[{self.platform_name}] Created indexes")
        except Exception as e:
            logger.warning(f"[{self.platform_name}] Notice creating indexes: {e}")

    def _load_node_batch(self, batch: list[dict]) -> None:
        """Load a batch of nodes using bulk array INSERT."""
        items = [
            f"{{ id: paper:{r['id']}, paper_id: {r['id']}, year: {r['year']}, "
            f"category: '{r['category']}', citation_count: {r['citation_count']} }}"
            for r in batch
        ]
        query = f"INSERT INTO paper [ {', '.join(items)} ];"
        self._execute_with_retry(query)

    def _load_relationship_batch(self, batch: list[dict]) -> None:
        """Load a batch of relationships using bulk array INSERT into relation table."""
        items = [f"{{ in: paper:{r['source']}, out: paper:{r['target']} }}" for r in batch]
        query = f"INSERT INTO cites [ {', '.join(items)} ];"
        self._execute_with_retry(query)

    def count_nodes(self) -> int:
        """Count total nodes."""
        try:
            res = self._execute_with_retry("SELECT count() AS count FROM paper GROUP ALL;")
            if isinstance(res, list) and res:
                r = res[0]
                if isinstance(r, dict) and "result" in r and r["result"]:
                    return r["result"][0].get("count", 0)
                elif isinstance(r, dict) and "count" in r:
                    return r.get("count", 0)
        except Exception as e:
            logger.warning(f"[{self.platform_name}] Count nodes error: {e}")
        return 0

    def count_relationships(self) -> int:
        """Count total relationships."""
        try:
            res = self._execute_with_retry("SELECT count() AS count FROM cites GROUP ALL;")
            if isinstance(res, list) and res:
                r = res[0]
                if isinstance(r, dict) and "result" in r and r["result"]:
                    return r["result"][0].get("count", 0)
                elif isinstance(r, dict) and "count" in r:
                    return r.get("count", 0)
        except Exception as e:
            logger.warning(f"[{self.platform_name}] Count rels error: {e}")
        return 0
