"""Neo4j Aura data loader with rate limiting and eager transaction execution."""

import os
import time
import logging
from typing import Any
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase

from .base import BaseLoader, LoadResult

logger = logging.getLogger(__name__)

# Suppress noisy driver notification warnings
logging.getLogger("neo4j.notifications").setLevel(logging.ERROR)


class Neo4jAuraLoader(BaseLoader):
    """Data loader for Neo4j Aura with rate limiting."""

    def __init__(self, platform_name: str = 'neo4j_aura', batch_size: int = 1000, rate_limit_rpm: int = 25):
        super().__init__(platform_name, batch_size)
        self.driver = None
        self.rate_limit_rpm = rate_limit_rpm

    def connect(self) -> None:
        """Connect to Neo4j Aura."""
        load_dotenv()
        uri = os.environ.get("NEO4J_URI")
        user = os.environ.get("NEO4J_USER", "neo4j")
        password = os.environ.get("NEO4J_PASSWORD")
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.driver.verify_connectivity()
        logger.info(f"[{self.platform_name}] Connected to Neo4j Aura at {uri}")

    def close(self) -> None:
        """Close the database connection."""
        if self.driver:
            self.driver.close()

    def create_schema(self) -> None:
        """Create schema constraints."""
        try:
            query = "CREATE CONSTRAINT IF NOT EXISTS FOR (p:Paper) REQUIRE p.id IS UNIQUE"
            self.driver.execute_query(query)
            logger.info(f"[{self.platform_name}] Created schema constraints")
        except Exception as e:
            logger.warning(f"[{self.platform_name}] Schema creation notice: {e}")

    def create_indexes(self) -> None:
        """Create indexes."""
        queries = [
            "CREATE INDEX IF NOT EXISTS FOR (p:Paper) ON (p.year)",
            "CREATE INDEX IF NOT EXISTS FOR (p:Paper) ON (p.category)"
        ]
        for query in queries:
            try:
                self.driver.execute_query(query)
            except Exception as e:
                logger.warning(f"[{self.platform_name}] Index creation notice: {e}")
        logger.info(f"[{self.platform_name}] Created indexes")

    def _apply_rate_limit(self) -> None:
        """Apply rate limiting."""
        delay = 60.0 / self.rate_limit_rpm
        logger.debug(f"[{self.platform_name}] Rate limiting: sleeping for {delay:.2f}s")
        time.sleep(delay)

    def _load_node_batch(self, batch: list[dict]) -> None:
        """Load a batch of nodes using UNWIND."""
        self._apply_rate_limit()
        query = """
        UNWIND $batch AS row 
        MERGE (p:Paper {id: row.id})
        ON CREATE SET p.year = row.year, p.category = row.category, p.citation_count = row.citation_count
        """
        self.driver.execute_query(query, batch=batch)

    def _load_relationship_batch(self, batch: list[dict]) -> None:
        """Load a batch of relationships using UNWIND."""
        self._apply_rate_limit()
        query = """
        UNWIND $batch AS row 
        MATCH (a:Paper {id: row.source}), (b:Paper {id: row.target}) 
        CREATE (a)-[:CITES]->(b)
        """
        self.driver.execute_query(query, batch=batch)

    def count_nodes(self) -> int:
        """Count total nodes."""
        query = "MATCH (p:Paper) RETURN count(p) as count"
        records, _, _ = self.driver.execute_query(query)
        return records[0]["count"] if records else 0

    def count_relationships(self) -> int:
        """Count total relationships."""
        query = "MATCH ()-[r:CITES]->() RETURN count(r) as count"
        records, _, _ = self.driver.execute_query(query)
        return records[0]["count"] if records else 0
