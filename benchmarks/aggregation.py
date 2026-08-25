"""Aggregation benchmark workloads."""
import logging
from typing import Any
from .base import BaseBenchmark, BenchmarkResult

logger = logging.getLogger(__name__)

class AggregationBenchmark(BaseBenchmark):
    """Aggregation benchmarks."""
    
    def run(self, node_ids: list[int]) -> BenchmarkResult:
        result = BenchmarkResult(platform=self.platform, benchmark_name="aggregation")
        
        # Count by category
        logger.info(f"[{self.platform}] Starting count_by_category")
        stats_cat = self._run_iterations(
            name="count_by_category",
            fn=self.executor.execute_aggregation_by_category,
            iterations=self.read_iterations,
            warmup=self.warmup_iterations
        )
        result.metrics["count_by_category"] = stats_cat
        
        # Stats by year
        logger.info(f"[{self.platform}] Starting stats_by_year")
        stats_yr = self._run_iterations(
            name="stats_by_year",
            fn=self.executor.execute_aggregation_by_year,
            iterations=self.read_iterations,
            warmup=self.warmup_iterations
        )
        result.metrics["stats_by_year"] = stats_yr
        
        return result
