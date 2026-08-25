"""ArangoDB data loader with automated database provisioning."""

import os
import logging
from typing import Any
from pathlib import Path
from dotenv import load_dotenv
from arango import ArangoClient

from .base import BaseLoader, LoadResult

logger = logging.getLogger(__name__)


class ArangoDBLoader(BaseLoader):
    """Data loader for ArangoDB."""

    def __init__(self, platform_name: str = 'arangodb', batch_size: int = 1000):
        super().__init__(platform_name, batch_size)
        self.client = None
        self.db = None
        self.papers = None
        self.cites = None

    def connect(self) -> None:
        """Connect to ArangoDB and ensure the benchmark database exists."""
        load_dotenv()
        hosts = os.environ.get("ARANGODB_HOSTS", "http://localhost:8529")
        username = os.environ.get("ARANGODB_USER", "root")
        password = os.environ.get("ARANGO_ROOT_PASSWORD") or os.environ.get("ARANGODB_PASSWORD", "benchmark")
        db_name = os.environ.get("ARANGODB_DB", "benchmark")

        self.client = ArangoClient(hosts=hosts)

        # Connect to _system to create database if it doesn't exist
        sys_db = self.client.db('_system', username=username, password=password)
        if not sys_db.has_database(db_name):
            sys_db.create_database(db_name)
            logger.info(f"[{self.platform_name}] Created database '{db_name}' in ArangoDB")

        self.db = self.client.db(db_name, username=username, password=password)
        logger.info(f"[{self.platform_name}] Connected to ArangoDB database '{db_name}' at {hosts}")

    def close(self) -> None:
        """Close the database connection."""
        if self.client:
            self.client.close()

    def create_schema(self) -> None:
        """Create collections and graph."""
        if not self.db.has_collection('papers'):
            self.db.create_collection('papers')
        if not self.db.has_collection('cites'):
            self.db.create_collection('cites', edge=True)

        self.papers = self.db.collection('papers')
        self.cites = self.db.collection('cites')

        if not self.db.has_graph('citation_graph'):
            self.db.create_graph('citation_graph', edge_definitions=[{
                'edge_collection': 'cites',
                'from_vertex_collections': ['papers'],
                'to_vertex_collections': ['papers']
            }])
        logger.info(f"[{self.platform_name}] Created collections and graph")

    def create_indexes(self) -> None:
        """Create indexes."""
        self.papers.add_persistent_index(fields=['id'], unique=True)
        self.papers.add_persistent_index(fields=['paper_id'])
        self.papers.add_persistent_index(fields=['year'])
        self.papers.add_persistent_index(fields=['category'])
        logger.info(f"[{self.platform_name}] Created indexes")

    def _load_node_batch(self, batch: list[dict]) -> None:
        """Load a batch of nodes."""
        docs = []
        for row in batch:
            docs.append({
                '_key': str(row['id']),
                'id': row['id'],
                'paper_id': row['id'],
                'year': row['year'],
                'category': row['category'],
                'citation_count': row['citation_count']
            })
        self.papers.insert_many(docs, overwrite=True)

    def _load_relationship_batch(self, batch: list[dict]) -> None:
        """Load a batch of relationships."""
        edges = []
        for row in batch:
            edges.append({
                '_from': f'papers/{row["source"]}',
                '_to': f'papers/{row["target"]}'
            })
        self.cites.insert_many(edges)

    def count_nodes(self) -> int:
        """Count total nodes."""
        return self.papers.count()

    def count_relationships(self) -> int:
        """Count total relationships."""
        return self.cites.count()
