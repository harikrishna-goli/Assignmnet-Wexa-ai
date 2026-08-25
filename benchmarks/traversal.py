"""Traversal benchmark workloads (1-hop, 2-hop, and 3-hop)."""

import logging
from typing import Any
from .base import BaseBenchmark, BenchmarkResult, LatencyStats

logger = logging.getLogger(__name__)


class TraversalBenchmark(BaseBenchmark):
    """1-hop, 2-hop, and 3-hop traversal benchmarks with progress logging."""

    def run(self, node_ids: list[int]) -> BenchmarkResult:
        """Run traversals from randomly chosen start nodes."""
        result = BenchmarkResult(platform=self.platform, benchmark_name="traversal")

        if not node_ids:
            result.errors.append("Empty node_ids provided")
            return result

        hops_to_run = [1, 2, 3]

        for hop in hops_to_run:
            name = f"{hop}_hop"
            logger.info(
                f"[{self.platform}] Starting {name} traversal "
                f"({self.warmup_iterations} warmup + {self.read_iterations} measured iterations)..."
            )

            # Pre-select random start nodes for warmup and measurement
            warmup_nodes = self.rng.choices(node_ids, k=self.warmup_iterations)
            measured_nodes = self.rng.choices(node_ids, k=self.read_iterations)

            # 1. Warmup
            for i, start_id in enumerate(warmup_nodes):
                try:
                    self.executor.execute_traversal(start_id, hop)
                except Exception as e:
                    logger.warning(f"[{self.platform}] Warmup error on {name} node {start_id}: {e}")

            # 2. Measure
            latencies = []
            for i, start_id in enumerate(measured_nodes):
                try:
                    elapsed_ns, _ = self._time_operation(
                        self.executor.execute_traversal, start_id, hop
                    )
                    latencies.append(elapsed_ns)
                except Exception as e:
                    logger.warning(f"[{self.platform}] Error on {name} node {start_id}: {e}")

                # Progress indicator every 25 iterations
                if (i + 1) % 25 == 0 or (i + 1) == self.read_iterations:
                    pct = int(((i + 1) / self.read_iterations) * 100)
                    recent_ms = (elapsed_ns / 1_000_000) if latencies else 0
                    logger.info(f"[{self.platform}] {name} progress: {i + 1}/{self.read_iterations} ({pct}%) - last query: {recent_ms:.1f}ms")

            stats = LatencyStats.from_latencies(name, latencies)
            result.metrics[name] = stats
            logger.info(
                f"[{self.platform}] {name} complete: p50={stats.p50_ms:.1f}ms, "
                f"p95={stats.p95_ms:.1f}ms, mean={stats.mean_ms:.1f}ms ({stats.iterations} queries)"
            )

        return result
