"""Abstract base class for database loaders."""
import csv
import time
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

@dataclass
class LoadResult:
    """Results from a data loading operation."""
    platform: str
    total_nodes: int = 0
    total_relationships: int = 0
    node_load_time_s: float = 0.0
    relationship_load_time_s: float = 0.0
    total_load_time_s: float = 0.0
    nodes_per_second: float = 0.0
    relationships_per_second: float = 0.0
    schema_create_time_s: float = 0.0
    index_create_time_s: float = 0.0
    errors: list[str] = field(default_factory=list)

class BaseLoader(ABC):
    """Abstract base for all database data loaders."""
    
    def __init__(self, platform_name: str, batch_size: int = 1000):
        self.platform_name = platform_name
        self.batch_size = batch_size
        self.result = LoadResult(platform=platform_name)
    
    @abstractmethod
    def connect(self) -> None:
        ...
    
    @abstractmethod
    def close(self) -> None:
        ...
    
    @abstractmethod
    def create_schema(self) -> None:
        ...
    
    @abstractmethod
    def create_indexes(self) -> None:
        ...
    
    @abstractmethod
    def _load_node_batch(self, batch: list[dict]) -> None:
        ...
    
    @abstractmethod
    def _load_relationship_batch(self, batch: list[dict]) -> None:
        ...
    
    @abstractmethod
    def count_nodes(self) -> int:
        ...
    
    @abstractmethod
    def count_relationships(self) -> int:
        ...
    
    def load_nodes(self, nodes_csv: Path) -> None:
        """Load nodes from CSV with batching and timing."""
        logger.info(f"[{self.platform_name}] Loading nodes from {nodes_csv}")
        rows = []
        with open(nodes_csv, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append({
                    'id': int(row['id']),
                    'year': int(row['year']),
                    'category': row['category'],
                    'citation_count': int(row['citation_count'])
                })
        
        start = time.perf_counter()
        for i in range(0, len(rows), self.batch_size):
            batch = rows[i:i + self.batch_size]
            self._load_node_batch(batch)
            if (i // self.batch_size) % 10 == 0:
                logger.info(f"[{self.platform_name}] Loaded {min(i + self.batch_size, len(rows))}/{len(rows)} nodes")
        
        elapsed = time.perf_counter() - start
        self.result.total_nodes = len(rows)
        self.result.node_load_time_s = elapsed
        self.result.nodes_per_second = len(rows) / elapsed if elapsed > 0 else 0
        logger.info(f"[{self.platform_name}] Loaded {len(rows)} nodes in {elapsed:.2f}s ({self.result.nodes_per_second:.0f} nodes/s)")
    
    def load_relationships(self, edges_csv: Path) -> None:
        """Load relationships from CSV with batching and timing."""
        logger.info(f"[{self.platform_name}] Loading relationships from {edges_csv}")
        rows = []
        with open(edges_csv, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append({
                    'source': int(row['source']),
                    'target': int(row['target'])
                })
        
        start = time.perf_counter()
        for i in range(0, len(rows), self.batch_size):
            batch = rows[i:i + self.batch_size]
            self._load_relationship_batch(batch)
            if (i // self.batch_size) % 10 == 0:
                logger.info(f"[{self.platform_name}] Loaded {min(i + self.batch_size, len(rows))}/{len(rows)} relationships")
        
        elapsed = time.perf_counter() - start
        self.result.total_relationships = len(rows)
        self.result.relationship_load_time_s = elapsed
        self.result.relationships_per_second = len(rows) / elapsed if elapsed > 0 else 0
        logger.info(f"[{self.platform_name}] Loaded {len(rows)} relationships in {elapsed:.2f}s ({self.result.relationships_per_second:.0f} rels/s)")
    
    def run_full_load(self, nodes_csv: Path, edges_csv: Path) -> LoadResult:
        """Execute complete load pipeline with timing."""
        total_start = time.perf_counter()
        
        # Schema
        schema_start = time.perf_counter()
        self.create_schema()
        self.result.schema_create_time_s = time.perf_counter() - schema_start
        
        # Indexes (before load for some DBs, after for others)
        idx_start = time.perf_counter()
        self.create_indexes()
        self.result.index_create_time_s = time.perf_counter() - idx_start
        
        # Load data
        self.load_nodes(nodes_csv)
        self.load_relationships(edges_csv)
        
        self.result.total_load_time_s = time.perf_counter() - total_start
        
        # Verify counts
        actual_nodes = self.count_nodes()
        actual_rels = self.count_relationships()
        logger.info(f"[{self.platform_name}] Verification: {actual_nodes} nodes, {actual_rels} relationships")
        
        if actual_nodes != self.result.total_nodes:
            self.result.errors.append(f"Node count mismatch: expected {self.result.total_nodes}, got {actual_nodes}")
        if actual_rels != self.result.total_relationships:
            self.result.errors.append(f"Relationship count mismatch: expected {self.result.total_relationships}, got {actual_rels}")
        
        return self.result
