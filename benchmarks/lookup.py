"""Lookup benchmark workloads (Point lookup and Filtered lookup)."""

import logging
from typing import Any
from .base import BaseBenchmark, BenchmarkResult, LatencyStats

logger = logging.getLogger(__name__)


class LookupBenchmark(BaseBenchmark):
    """Point lookup and filtered lookup benchmarks."""

    def run(self, node_ids: list[int]) -> BenchmarkResult:
        result = BenchmarkResult(platform=self.platform, benchmark_name="lookup")

        if not node_ids:
            result.errors.append("Empty node_ids provided")
            return result

        categories = ["hep-th", "hep-ph", "hep-lat", "gr-qc", "astro-ph"]

        # ---------------------------------------------------------
        # 1. Point lookup (by indexed Paper.id)
        # ---------------------------------------------------------
        logger.info(
            f"[{self.platform}] Starting point_lookup "
            f"({self.warmup_iterations} warmup + {self.read_iterations} measured iterations)..."
        )
        lookup_ids = self.rng.choices(node_ids, k=self.read_iterations + self.warmup_iterations)

        # Warmup
        for i in range(self.warmup_iterations):
            try:
                self.executor.execute_point_lookup(lookup_ids[i])
            except Exception as e:
                logger.warning(f"[{self.platform}] Warmup error on point_lookup: {e}")

        # Measure
        latencies = []
        for i in range(self.read_iterations):
            idx = self.warmup_iterations + i
            try:
                elapsed_ns, _ = self._time_operation(self.executor.execute_point_lookup, lookup_ids[idx])
                latencies.append(elapsed_ns)
            except Exception as e:
                logger.warning(f"[{self.platform}] Error on point_lookup: {e}")

            if (i + 1) % 25 == 0 or (i + 1) == self.read_iterations:
                logger.info(f"[{self.platform}] point_lookup progress: {i + 1}/{self.read_iterations}")

        stats = LatencyStats.from_latencies("point_lookup", latencies)
        result.metrics["point_lookup"] = stats
        logger.info(f"[{self.platform}] point_lookup complete: p50={stats.p50_ms:.1f}ms, p95={stats.p95_ms:.1f}ms")

        # ---------------------------------------------------------
        # 2. Filtered lookup (by indexed year & category)
        # ---------------------------------------------------------
        logger.info(
            f"[{self.platform}] Starting filtered_lookup "
            f"({self.warmup_iterations} warmup + {self.read_iterations} measured iterations)..."
        )
        latencies = []

        # Warmup
        for i in range(self.warmup_iterations):
            year = self.rng.randint(1992, 2003)
            category = self.rng.choice(categories)
            try:
                self.executor.execute_filtered_lookup(year, category, limit=50)
            except Exception as e:
                logger.warning(f"[{self.platform}] Warmup error on filtered_lookup: {e}")

        # Measure
        for i in range(self.read_iterations):
            year = self.rng.randint(1992, 2003)
            category = self.rng.choice(categories)
            try:
                elapsed_ns, _ = self._time_operation(self.executor.execute_filtered_lookup, year, category, limit=50)
                latencies.append(elapsed_ns)
            except Exception as e:
                logger.warning(f"[{self.platform}] Error on filtered_lookup: {e}")

            if (i + 1) % 25 == 0 or (i + 1) == self.read_iterations:
                logger.info(f"[{self.platform}] filtered_lookup progress: {i + 1}/{self.read_iterations}")

        stats = LatencyStats.from_latencies("filtered_lookup", latencies)
        result.metrics["filtered_lookup"] = stats
        logger.info(f"[{self.platform}] filtered_lookup complete: p50={stats.p50_ms:.1f}ms, p95={stats.p95_ms:.1f}ms")

        return result
