"""Memgraph data loader using Neo4j driver."""
import os
import logging
from typing import Any
from pathlib import Path
from neo4j import GraphDatabase

from .base import BaseLoader, LoadResult

logger = logging.getLogger(__name__)

class MemgraphLoader(BaseLoader):
    """Data loader for Memgraph."""

    def __init__(self, platform_name: str = 'memgraph', batch_size: int = 1000):
        super().__init__(platform_name, batch_size)
        self.driver = None

    def connect(self) -> None:
        """Connect to Memgraph."""
        uri = os.environ.get("MEMGRAPH_URI", "bolt://localhost:7688")
        user = os.environ.get("MEMGRAPH_USER", "")
        password = os.environ.get("MEMGRAPH_PASSWORD", "")
        
        auth = (user, password) if user else None
        self.driver = GraphDatabase.driver(uri, auth=auth)
        logger.info(f"[{self.platform_name}] Connected to Memgraph at {uri}")

    def close(self) -> None:
        """Close the database connection."""
        if self.driver:
            self.driver.close()

    def create_schema(self) -> None:
        """Create schema indexes for Memgraph."""
        # Memgraph community doesn't support unique constraints, so we use an index
        query = "CREATE INDEX ON :Paper(id);"
        with self.driver.session() as session:
            session.run(query)
        logger.info(f"[{self.platform_name}] Created schema indexes")

    def create_indexes(self) -> None:
        """Create indexes."""
        queries = [
            "CREATE INDEX ON :Paper(year);",
            "CREATE INDEX ON :Paper(category);"
        ]
        with self.driver.session() as session:
            for query in queries:
                session.run(query)
        logger.info(f"[{self.platform_name}] Created indexes")

    def _load_node_batch(self, batch: list[dict]) -> None:
        """Load a batch of nodes using UNWIND."""
        query = """
        UNWIND $batch AS row 
        CREATE (p:Paper {id: row.id, year: row.year, category: row.category, citation_count: row.citation_count})
        """
        with self.driver.session() as session:
            session.run(query, batch=batch)

    def _load_relationship_batch(self, batch: list[dict]) -> None:
        """Load a batch of relationships using UNWIND."""
        query = """
        UNWIND $batch AS row 
        MATCH (a:Paper {id: row.source}), (b:Paper {id: row.target}) 
        CREATE (a)-[:CITES]->(b)
        """
        with self.driver.session() as session:
            session.run(query, batch=batch)

    def count_nodes(self) -> int:
        """Count total nodes."""
        query = "MATCH (p:Paper) RETURN count(p) as count"
        with self.driver.session() as session:
            result = session.run(query)
            return result.single()["count"]

    def count_relationships(self) -> int:
        """Count total relationships."""
        query = "MATCH ()-[r:CITES]->() RETURN count(r) as count"
        with self.driver.session() as session:
            result = session.run(query)
            return result.single()["count"]
