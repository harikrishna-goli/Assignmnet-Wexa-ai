"""
Full benchmark orchestrator — loads data, runs all workloads, generates report.

Usage:
    python -m runners.run_all
    python -m runners.run_all --platforms cognodb memgraph
    python -m runners.run_all --skip-load
"""

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path

import yaml
from dotenv import load_dotenv

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from loaders import LOADER_REGISTRY
from benchmarks.executors import create_executor
from benchmarks.traversal import TraversalBenchmark
from benchmarks.lookup import LookupBenchmark
from benchmarks.aggregation import AggregationBenchmark
from benchmarks.mixed_workload import MixedWorkloadBenchmark

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logging.getLogger("neo4j.notifications").setLevel(logging.ERROR)
logging.getLogger("neo4j").setLevel(logging.WARNING)
logging.getLogger("urllib3.connectionpool").setLevel(logging.ERROR)
logging.getLogger("urllib3").setLevel(logging.ERROR)
logger = logging.getLogger("benchmark")


def load_config(config_path: Path) -> dict:
    """Load benchmark configuration from YAML."""
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def prepare_dataset(config: dict) -> tuple[Path, Path]:
    """Download and prepare the dataset. Returns (nodes_csv, edges_csv)."""
    data_dir = PROJECT_ROOT / config["dataset"]["data_dir"]
    nodes_csv = data_dir / "nodes.csv"
    edges_csv = data_dir / "edges.csv"

    if nodes_csv.exists() and edges_csv.exists():
        logger.info("Dataset already prepared, skipping download/prepare.")
        return nodes_csv, edges_csv

    logger.info("Downloading dataset...")
    from data.download import main as download_main
    download_main()

    logger.info("Preparing dataset...")
    from data.prepare import main as prepare_main
    prepare_main()

    return nodes_csv, edges_csv


def load_node_ids(nodes_csv: Path) -> list[int]:
    """Load all node IDs from the prepared CSV."""
    import csv
    ids = []
    with open(nodes_csv, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ids.append(int(row["id"]))
    return ids


def run_platform_benchmark(
    platform_name: str,
    platform_config: dict,
    benchmark_config: dict,
    nodes_csv: Path,
    edges_csv: Path,
    node_ids: list[int],
    results_dir: Path,
    skip_load: bool = False,
) -> dict:
    """Run the full benchmark suite for a single platform."""
    logger.info(f"\n{'='*60}")
    logger.info(f"  BENCHMARKING: {platform_name.upper()}")
    logger.info(f"{'='*60}\n")

    all_results = {"platform": platform_name, "load": None, "benchmarks": {}}

    # --- Step 1: Load data ---
    if not skip_load:
        try:
            loader_cls = LOADER_REGISTRY.get(platform_name)
            if loader_cls is None:
                logger.error(f"No loader registered for platform: {platform_name}")
                return all_results

            loader = loader_cls(
                platform_name=platform_name,
                batch_size=benchmark_config.get("batch_size", 1000),
            )
            loader.connect()
            load_result = loader.run_full_load(nodes_csv, edges_csv)
            all_results["load"] = {
                "total_nodes": load_result.total_nodes,
                "total_relationships": load_result.total_relationships,
                "node_load_time_s": round(load_result.node_load_time_s, 3),
                "relationship_load_time_s": round(load_result.relationship_load_time_s, 3),
                "total_load_time_s": round(load_result.total_load_time_s, 3),
                "nodes_per_second": round(load_result.nodes_per_second, 1),
                "relationships_per_second": round(load_result.relationships_per_second, 1),
                "errors": load_result.errors,
            }
            loader.close()
            logger.info(f"[{platform_name}] Data loaded successfully.")
        except Exception as e:
            logger.error(f"[{platform_name}] Load failed: {e}", exc_info=True)
            all_results["load"] = {"error": str(e)}
            return all_results
    else:
        logger.info(f"[{platform_name}] Skipping data load (--skip-load).")

    # --- Step 2: Create query executor ---
    try:
        executor = create_executor(platform_name, platform_config)
    except Exception as e:
        logger.error(f"[{platform_name}] Failed to create executor: {e}", exc_info=True)
        return all_results

    bc = benchmark_config

    # --- Step 3: Traversal benchmark ---
    try:
        logger.info(f"[{platform_name}] Running traversal benchmark...")
        tb = TraversalBenchmark(
            executor=executor,
            platform=platform_name,
            warmup_iterations=bc["warmup_iterations"],
            read_iterations=bc["read_iterations"],
            num_start_nodes=bc["num_start_nodes"],
            random_seed=bc["random_seed"],
        )
        trav_result = tb.run(node_ids)
        trav_result.save(results_dir)
        all_results["benchmarks"]["traversal"] = trav_result.to_dict()
    except Exception as e:
        logger.error(f"[{platform_name}] Traversal benchmark failed: {e}", exc_info=True)
        all_results["benchmarks"]["traversal"] = {"error": str(e)}

    # --- Step 4: Lookup benchmark ---
    try:
        logger.info(f"[{platform_name}] Running lookup benchmark...")
        lb = LookupBenchmark(
            executor=executor,
            platform=platform_name,
            warmup_iterations=bc["warmup_iterations"],
            read_iterations=bc["read_iterations"],
            num_start_nodes=bc["num_start_nodes"],
            random_seed=bc["random_seed"],
        )
        lookup_result = lb.run(node_ids)
        lookup_result.save(results_dir)
        all_results["benchmarks"]["lookup"] = lookup_result.to_dict()
    except Exception as e:
        logger.error(f"[{platform_name}] Lookup benchmark failed: {e}", exc_info=True)
        all_results["benchmarks"]["lookup"] = {"error": str(e)}

    # --- Step 5: Aggregation benchmark ---
    try:
        logger.info(f"[{platform_name}] Running aggregation benchmark...")
        ab = AggregationBenchmark(
            executor=executor,
            platform=platform_name,
            warmup_iterations=bc["warmup_iterations"],
            read_iterations=bc["read_iterations"],
            random_seed=bc["random_seed"],
        )
        agg_result = ab.run(node_ids)
        agg_result.save(results_dir)
        all_results["benchmarks"]["aggregation"] = agg_result.to_dict()
    except Exception as e:
        logger.error(f"[{platform_name}] Aggregation benchmark failed: {e}", exc_info=True)
        all_results["benchmarks"]["aggregation"] = {"error": str(e)}

    # --- Step 6: Mixed workload benchmark ---
    try:
        logger.info(f"[{platform_name}] Running mixed workload benchmark...")
        mw = MixedWorkloadBenchmark(
            executor=executor,
            platform=platform_name,
            concurrency_levels=bc["concurrency_levels"],
            duration_seconds=bc["mixed_duration_seconds"],
            read_write_ratio=bc["read_write_ratio"],
            random_seed=bc["random_seed"],
        )
        mixed_result = mw.run(node_ids)
        mixed_result.save(results_dir)
        all_results["benchmarks"]["mixed_workload"] = mixed_result.to_dict()
    except Exception as e:
        logger.error(f"[{platform_name}] Mixed workload failed: {e}", exc_info=True)
        all_results["benchmarks"]["mixed_workload"] = {"error": str(e)}

    # Cleanup
    try:
        executor.close()
    except Exception:
        pass

    return all_results


def main():
    parser = argparse.ArgumentParser(description="CognoDB Graph Database Benchmark Suite")
    parser.add_argument(
        "--platforms",
        nargs="+",
        default=None,
        help="Platforms to benchmark (default: all configured platforms)",
    )
    parser.add_argument(
        "--skip-load",
        action="store_true",
        help="Skip data loading (assumes data is already loaded)",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=str(PROJECT_ROOT / "config.yaml"),
        help="Path to config file",
    )
    args = parser.parse_args()

    # Load environment variables
    env_path = PROJECT_ROOT / ".env"
    if env_path.exists():
        load_dotenv(env_path)

    # Load config
    config = load_config(Path(args.config))
    benchmark_config = config["benchmark"]
    platforms_config = config["platforms"]

    # Filter platforms if specified
    platform_names = args.platforms or list(platforms_config.keys())
    logger.info(f"Platforms to benchmark: {platform_names}")

    # Prepare dataset
    nodes_csv, edges_csv = prepare_dataset(config)
    node_ids = load_node_ids(nodes_csv)
    logger.info(f"Loaded {len(node_ids)} node IDs for benchmarking.")

    # Results directory
    results_dir = PROJECT_ROOT / "results"
    results_dir.mkdir(exist_ok=True)

    # Run benchmarks for each platform
    all_platform_results = {}
    for platform_name in platform_names:
        if platform_name not in platforms_config:
            logger.warning(f"Platform '{platform_name}' not found in config, skipping.")
            continue

        platform_config = platforms_config[platform_name]
        try:
            result = run_platform_benchmark(
                platform_name=platform_name,
                platform_config=platform_config,
                benchmark_config=benchmark_config,
                nodes_csv=nodes_csv,
                edges_csv=edges_csv,
                node_ids=node_ids,
                results_dir=results_dir,
                skip_load=args.skip_load,
            )
            all_platform_results[platform_name] = result
        except Exception as e:
            logger.error(f"Platform {platform_name} failed entirely: {e}", exc_info=True)
            all_platform_results[platform_name] = {"error": str(e)}

    # Save consolidated results
    consolidated_path = results_dir / "all_results.json"
    with open(consolidated_path, "w") as f:
        json.dump(all_platform_results, f, indent=2, default=str)
    logger.info(f"\nConsolidated results saved to {consolidated_path}")

    # Generate report
    logger.info("\nGenerating report...")
    try:
        from runners.report import generate_report
        generate_report(results_dir, PROJECT_ROOT / "charts")
    except Exception as e:
        logger.error(f"Report generation failed: {e}", exc_info=True)

    logger.info("\n" + "=" * 60)
    logger.info("  BENCHMARK SUITE COMPLETE")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
