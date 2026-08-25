"""
Run benchmark for a single platform.

Usage:
    python -m runners.run_single --platform cognodb
    python -m runners.run_single --platform memgraph --skip-load
"""

import argparse
import json
import logging
import os
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from runners.run_all import (
    load_config,
    load_node_ids,
    prepare_dataset,
    run_platform_benchmark,
)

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


def main():
    parser = argparse.ArgumentParser(description="Run benchmark for a single platform")
    parser.add_argument(
        "--platform",
        type=str,
        required=True,
        help="Platform to benchmark (cognodb, neo4j_aura, memgraph, arangodb, surrealdb)",
    )
    parser.add_argument("--skip-load", action="store_true", help="Skip data loading")
    parser.add_argument(
        "--config",
        type=str,
        default=str(PROJECT_ROOT / "config.yaml"),
        help="Path to config file",
    )
    args = parser.parse_args()

    # Load environment
    env_path = PROJECT_ROOT / ".env"
    if env_path.exists():
        load_dotenv(env_path)

    config = load_config(Path(args.config))

    if args.platform not in config["platforms"]:
        logger.error(
            f"Platform '{args.platform}' not found. "
            f"Available: {list(config['platforms'].keys())}"
        )
        sys.exit(1)

    # Prepare dataset
    nodes_csv, edges_csv = prepare_dataset(config)
    node_ids = load_node_ids(nodes_csv)

    results_dir = PROJECT_ROOT / "results"
    results_dir.mkdir(exist_ok=True)

    # Run
    result = run_platform_benchmark(
        platform_name=args.platform,
        platform_config=config["platforms"][args.platform],
        benchmark_config=config["benchmark"],
        nodes_csv=nodes_csv,
        edges_csv=edges_csv,
        node_ids=node_ids,
        results_dir=results_dir,
        skip_load=args.skip_load,
    )

    # Save
    output_path = results_dir / f"{args.platform}_full_results.json"
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    logger.info(f"Results saved to {output_path}")


if __name__ == "__main__":
    main()
