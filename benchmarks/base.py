"""Base benchmark infrastructure with timing, statistics, and query abstraction."""
import time
import logging
import random
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Callable
import numpy as np

logger = logging.getLogger(__name__)

@dataclass 
class LatencyStats:
    """Statistical summary of latency measurements."""
    name: str
    iterations: int
    p50_ms: float
    p95_ms: float
    p99_ms: float
    mean_ms: float
    stddev_ms: float
    min_ms: float
    max_ms: float
    
    @classmethod
    def from_latencies(cls, name: str, latencies_ns: list[int]) -> 'LatencyStats':
        """Compute stats from a list of latencies in nanoseconds."""
        if not latencies_ns:
            return cls(name=name, iterations=0, p50_ms=0, p95_ms=0, p99_ms=0,
                      mean_ms=0, stddev_ms=0, min_ms=0, max_ms=0)
        arr = np.array(latencies_ns, dtype=np.float64) / 1_000_000  # ns -> ms
        return cls(
            name=name,
            iterations=len(arr),
            p50_ms=round(float(np.percentile(arr, 50)), 3),
            p95_ms=round(float(np.percentile(arr, 95)), 3),
            p99_ms=round(float(np.percentile(arr, 99)), 3),
            mean_ms=round(float(np.mean(arr)), 3),
            stddev_ms=round(float(np.std(arr)), 3),
            min_ms=round(float(np.min(arr)), 3),
            max_ms=round(float(np.max(arr)), 3),
        )

@dataclass
class BenchmarkResult:
    """Complete results from a benchmark run."""
    platform: str
    benchmark_name: str
    metrics: dict[str, LatencyStats] = field(default_factory=dict)
    throughput: dict[str, float] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        d = asdict(self)
        return d
    
    def save(self, output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"{self.platform}_{self.benchmark_name}.json"
        with open(path, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
        return path


class QueryExecutor(ABC):
    """Abstract query executor — each platform implements this."""
    
    @abstractmethod
    def execute_traversal(self, start_id: int, hops: int) -> list[Any]: ...
    
    @abstractmethod
    def execute_point_lookup(self, paper_id: int) -> dict | None: ...
    
    @abstractmethod
    def execute_filtered_lookup(self, year: int, category: str, limit: int) -> list[dict]: ...
    
    @abstractmethod
    def execute_aggregation_by_category(self) -> list[dict]: ...
    
    @abstractmethod
    def execute_aggregation_by_year(self) -> list[dict]: ...
    
    @abstractmethod
    def execute_write(self, source_id: int, target_id: int) -> bool: ...
    
    @abstractmethod
    def close(self) -> None: ...


class BaseBenchmark(ABC):
    """Base class for all benchmark workloads."""
    
    def __init__(self, executor: QueryExecutor, platform: str,
                 warmup_iterations: int = 20, read_iterations: int = 100,
                 num_start_nodes: int = 50, random_seed: int = 42):
        self.executor = executor
        self.platform = platform
        self.warmup_iterations = warmup_iterations
        self.read_iterations = read_iterations
        self.num_start_nodes = num_start_nodes
        self.rng = random.Random(random_seed)
    
    def _time_operation(self, fn: Callable, *args, **kwargs) -> tuple[int, Any]:
        """Time a single operation. Returns (latency_ns, result)."""
        start = time.perf_counter_ns()
        result = fn(*args, **kwargs)
        elapsed = time.perf_counter_ns() - start
        return elapsed, result
    
    def _run_iterations(self, name: str, fn: Callable, iterations: int,
                       warmup: int, *args, **kwargs) -> LatencyStats:
        """Run warmup + measured iterations and return stats."""
        # Warmup
        for i in range(warmup):
            try:
                fn(*args, **kwargs)
            except Exception as e:
                logger.warning(f"[{self.platform}] Warmup error on {name}: {e}")
        
        # Measure
        latencies = []
        for i in range(iterations):
            try:
                elapsed_ns, _ = self._time_operation(fn, *args, **kwargs)
                latencies.append(elapsed_ns)
            except Exception as e:
                logger.warning(f"[{self.platform}] Error on {name} iteration {i}: {e}")
        
        stats = LatencyStats.from_latencies(name, latencies)
        logger.info(f"[{self.platform}] {name}: p50={stats.p50_ms:.1f}ms p95={stats.p95_ms:.1f}ms ({stats.iterations} iters)")
        return stats
    
    @abstractmethod
    def run(self, node_ids: list[int]) -> BenchmarkResult:
        ...
