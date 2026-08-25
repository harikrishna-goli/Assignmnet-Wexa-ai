"""CognoDB data loader using Neo4j driver with eager transaction execution."""

import os
import logging
from typing import Any
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase

from .base import BaseLoader, LoadResult

logger = logging.getLogger(__name__)

# Suppress noisy driver notification warnings
logging.getLogger("neo4j.notifications").setLevel(logging.ERROR)


class CognoDBLoader(BaseLoader):
    """Data loader for CognoDB using the Neo4j Bolt protocol."""

    def __init__(self, platform_name: str = 'cognodb', batch_size: int = 1000):
        super().__init__(platform_name, batch_size)
        self.driver = None

    def connect(self) -> None:
        """Connect to CognoDB using Neo4j driver."""
        load_dotenv()
        uri = os.environ.get("COGNODB_URI", "bolt://localhost:7687")
        user = os.environ.get("COGNODB_USER", "cognodb")
        password = os.environ.get("COGNODB_PASSWORD", "")
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.driver.verify_connectivity()
        logger.info(f"[{self.platform_name}] Connected to CognoDB at {uri}")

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

    def _load_node_batch(self, batch: list[dict]) -> None:
        """Load a batch of nodes using UNWIND with eager execution."""
        query = """
        UNWIND $batch AS row 
        MERGE (p:Paper {id: row.id})
        ON CREATE SET p.year = row.year, p.category = row.category, p.citation_count = row.citation_count
        """
        self.driver.execute_query(query, batch=batch)

    def _load_relationship_batch(self, batch: list[dict]) -> None:
        """Load a batch of relationships using UNWIND with eager execution."""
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
