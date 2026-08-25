"""Mixed read/write workload benchmark."""
import time
import random
import logging
import concurrent.futures
from typing import Any
from .base import BaseBenchmark, BenchmarkResult, LatencyStats

logger = logging.getLogger(__name__)


class MixedWorkloadBenchmark(BaseBenchmark):
    """Concurrent mixed reads (80%) and writes (20%) workload."""

    def __init__(self, executor, platform: str, duration_seconds: int = 60,
                 concurrency_levels: list[int] | None = None,
                 read_write_ratio: float = 0.8, *args, **kwargs):
        super().__init__(executor, platform, *args, **kwargs)
        self.duration_seconds = duration_seconds
        self.concurrency_levels = concurrency_levels or [1, 10, 40]
        self.read_write_ratio = read_write_ratio

    def _worker_task(self, worker_id: int, duration: float,
                     node_ids: list[int], seed: int):
        """Run queries for a specified duration. Each worker has its own RNG."""
        # Thread-safe: each worker gets its own Random instance
        rng = random.Random(seed + worker_id)
        end_time = time.time() + duration
        latencies = []
        reads = 0
        writes = 0
        errors = 0
        executor = self.executor

        while time.time() < end_time:
            is_read = rng.random() < self.read_write_ratio

            try:
                start_ns = time.perf_counter_ns()

                if is_read:
                    # 50% 1-hop traversal, 50% point lookup
                    if rng.random() < 0.5:
                        start_id = rng.choice(node_ids)
                        executor.execute_traversal(start_id, 1)
                    else:
                        paper_id = rng.choice(node_ids)
                        executor.execute_point_lookup(paper_id)
                    reads += 1
                else:
                    source_id = rng.choice(node_ids)
                    target_id = rng.choice(node_ids)
                    executor.execute_write(source_id, target_id)
                    writes += 1

                elapsed_ns = time.perf_counter_ns() - start_ns
                latencies.append(elapsed_ns)
            except Exception as e:
                errors += 1
                if errors <= 5 or rng.random() < 0.01:
                    logger.warning(f"[{self.platform}] Worker {worker_id} error: {e}")

        return latencies, reads, writes, errors

    def run(self, node_ids: list[int]) -> BenchmarkResult:
        result = BenchmarkResult(platform=self.platform, benchmark_name="mixed_workload")

        if not node_ids:
            result.errors.append("Empty node_ids provided")
            return result

        base_seed = self.rng.randint(0, 100000)

        for concurrency in self.concurrency_levels:
            logger.info(
                f"[{self.platform}] Mixed workload: {concurrency} clients, "
                f"{self.duration_seconds}s, {self.read_write_ratio:.0%} reads"
            )

            all_latencies = []
            total_reads = 0
            total_writes = 0
            total_errors = 0

            start_time = time.time()

            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
                futures = [
                    pool.submit(
                        self._worker_task, i, self.duration_seconds,
                        node_ids, base_seed + concurrency * 1000
                    )
                    for i in range(concurrency)
                ]

                for future in concurrent.futures.as_completed(futures):
                    try:
                        worker_latencies, r, w, e = future.result()
                        all_latencies.extend(worker_latencies)
                        total_reads += r
                        total_writes += w
                        total_errors += e
                    except Exception as e:
                        logger.error(f"[{self.platform}] Worker task failed: {e}")

            actual_duration = time.time() - start_time
            total_ops = total_reads + total_writes
            throughput = total_ops / actual_duration if actual_duration > 0 else 0

            # Use consistent key naming that report.py can parse
            qps_key = f"qps_{concurrency}_clients"
            latency_key = f"latency_{concurrency}_clients"

            stats = LatencyStats.from_latencies(latency_key, all_latencies)

            result.metrics[latency_key] = stats
            result.throughput[qps_key] = round(throughput, 2)
            result.metadata[f"reads_{concurrency}_clients"] = total_reads
            result.metadata[f"writes_{concurrency}_clients"] = total_writes
            result.metadata[f"errors_{concurrency}_clients"] = total_errors
            result.metadata[f"duration_{concurrency}_clients"] = round(actual_duration, 2)

            logger.info(
                f"[{self.platform}] c={concurrency}: {throughput:.1f} ops/s, "
                f"p50={stats.p50_ms:.1f}ms, p95={stats.p95_ms:.1f}ms, "
                f"reads={total_reads}, writes={total_writes}, errors={total_errors}"
            )

        return result
