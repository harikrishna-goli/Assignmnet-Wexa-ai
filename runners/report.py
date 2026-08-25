"""
Report generator — reads benchmark results JSON and generates markdown tables + charts.

Usage:
    python -m runners.report
    python -m runners.report --results-dir results/ --charts-dir charts/
"""

import os
import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".matplotlib_cache"))
sys.path.insert(0, str(PROJECT_ROOT))

logger = logging.getLogger(__name__)


def load_results(results_dir: Path) -> dict:
    """Load consolidated results from all json files."""
    consolidated = results_dir / "all_results.json"
    if consolidated.exists():
        with open(consolidated, "r") as f:
            return json.load(f)

    results = {}

    # 1. Load from *_full_results.json if present
    for f in sorted(results_dir.glob("*_full_results.json")):
        platform = f.stem.replace("_full_results", "")
        try:
            with open(f, "r") as fp:
                results[platform] = json.load(fp)
        except Exception as e:
            logger.warning(f"Error reading {f}: {e}")

    # 2. Discover and merge individual benchmark files <platform>_<benchmark>.json
    known_benchmarks = ["traversal", "lookup", "aggregation", "mixed_workload"]
    for f in sorted(results_dir.glob("*.json")):
        if f.name in ["all_results.json", ".gitkeep"] or f.name.endswith("_full_results.json"):
            continue
        for b_name in known_benchmarks:
            if f.stem.endswith(f"_{b_name}"):
                platform = f.stem[:-len(f"_{b_name}")]
                if platform not in results:
                    results[platform] = {"platform": platform, "load": None, "benchmarks": {}}
                if "benchmarks" not in results[platform]:
                    results[platform]["benchmarks"] = {}
                if b_name not in results[platform]["benchmarks"]:
                    try:
                        with open(f, "r") as fp:
                            results[platform]["benchmarks"][b_name] = json.load(fp)
                    except Exception as e:
                        logger.warning(f"Error reading {f}: {e}")
                break

    return results


def _safe_get(d: dict, *keys, default="—") -> Any:
    """Safely navigate nested dict keys."""
    current = d
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key, None)
        else:
            return default
        if current is None:
            return default
    return current


def _metric_val(result: dict, benchmark: str, metric_name: str, stat: str) -> str:
    """Extract a specific metric value from benchmark results."""
    metrics = _safe_get(result, "benchmarks", benchmark, "metrics", default=None)
    if metrics is None:
        return "—"
    metric = metrics.get(metric_name, None)
    if metric is None:
        return "—"
    val = metric.get(stat, None)
    if val is None:
        return "—"
    return f"{val:.1f}" if isinstance(val, (int, float)) else str(val)


def generate_ingest_table(results: dict) -> str:
    """Generate markdown table for data loading metrics."""
    lines = [
        "### Data Loading (Ingest Throughput)",
        "",
        "| Platform | Nodes/sec | Rels/sec | Node Load (s) | Rel Load (s) | Total Load (s) | Errors |",
        "|----------|-----------|----------|---------------|--------------|----------------|--------|",
    ]

    for platform, data in sorted(results.items()):
        load = _safe_get(data, "load", default=None)
        if load is None or "error" in (load or {}):
            err = _safe_get(data, "load", "error", default="N/A")
            lines.append(f"| {platform} | — | — | — | — | — | {err} |")
            continue
        lines.append(
            f"| {platform} "
            f"| {load.get('nodes_per_second', '—'):,} "
            f"| {load.get('relationships_per_second', '—'):,} "
            f"| {load.get('node_load_time_s', '—')} "
            f"| {load.get('relationship_load_time_s', '—')} "
            f"| {load.get('total_load_time_s', '—')} "
            f"| {', '.join(load.get('errors', [])) or 'None'} |"
        )

    return "\n".join(lines)


def generate_traversal_table(results: dict) -> str:
    """Generate markdown table for traversal benchmark."""
    lines = [
        "### Traversal Latency (ms)",
        "",
        "| Platform | 1-hop p50 | 1-hop p95 | 2-hop p50 | 2-hop p95 | 3-hop p50 | 3-hop p95 |",
        "|----------|-----------|-----------|-----------|-----------|-----------|-----------|",
    ]

    for platform, data in sorted(results.items()):
        cols = [platform]
        for hop in ["1_hop", "2_hop", "3_hop"]:
            cols.append(_metric_val(data, "traversal", hop, "p50_ms"))
            cols.append(_metric_val(data, "traversal", hop, "p95_ms"))
        lines.append("| " + " | ".join(cols) + " |")

    return "\n".join(lines)


def generate_lookup_table(results: dict) -> str:
    """Generate markdown table for lookup benchmark."""
    lines = [
        "### Lookup Latency (ms)",
        "",
        "| Platform | Point p50 | Point p95 | Filtered p50 | Filtered p95 |",
        "|----------|-----------|-----------|--------------|--------------|",
    ]

    for platform, data in sorted(results.items()):
        cols = [platform]
        for metric in ["point_lookup", "filtered_lookup"]:
            cols.append(_metric_val(data, "lookup", metric, "p50_ms"))
            cols.append(_metric_val(data, "lookup", metric, "p95_ms"))
        lines.append("| " + " | ".join(cols) + " |")

    return "\n".join(lines)


def generate_aggregation_table(results: dict) -> str:
    """Generate markdown table for aggregation benchmark."""
    lines = [
        "### Aggregation Latency (ms)",
        "",
        "| Platform | Count-by-category p50 | Count-by-category p95 | Stats-by-year p50 | Stats-by-year p95 |",
        "|----------|-----------------------|-----------------------|-------------------|-------------------|",
    ]

    for platform, data in sorted(results.items()):
        cols = [platform]
        for metric in ["count_by_category", "stats_by_year"]:
            cols.append(_metric_val(data, "aggregation", metric, "p50_ms"))
            cols.append(_metric_val(data, "aggregation", metric, "p95_ms"))
        lines.append("| " + " | ".join(cols) + " |")

    return "\n".join(lines)


def generate_mixed_table(results: dict) -> str:
    """Generate markdown table for mixed workload benchmark."""
    lines = [
        "### Mixed Workload (Concurrent Read/Write)",
        "",
        "| Platform | Concurrency | QPS | p50 (ms) | p95 (ms) | Reads | Writes | Errors |",
        "|----------|-------------|-----|----------|----------|-------|--------|--------|",
    ]

    for platform, data in sorted(results.items()):
        mixed = _safe_get(data, "benchmarks", "mixed_workload", default=None)
        if mixed is None or "error" in (mixed or {}):
            lines.append(f"| {platform} | — | — | — | — | — | — | — |")
            continue

        throughput = mixed.get("throughput", {})
        metrics = mixed.get("metrics", {})
        metadata = mixed.get("metadata", {})

        for key in sorted(throughput.keys()):
            if key.startswith("qps_"):
                concurrency = key.replace("qps_", "").replace("_clients", "")
                qps = throughput.get(key, "—")
                metric_key = f"latency_{concurrency}_clients"
                p50 = _safe_get(metrics, metric_key, "p50_ms", default="—")
                p95 = _safe_get(metrics, metric_key, "p95_ms", default="—")
                reads = metadata.get(f"reads_{concurrency}_clients", "—")
                writes = metadata.get(f"writes_{concurrency}_clients", "—")
                errors = metadata.get(f"errors_{concurrency}_clients", "—")

                p50_str = f"{p50:.1f}" if isinstance(p50, (int, float)) else str(p50)
                p95_str = f"{p95:.1f}" if isinstance(p95, (int, float)) else str(p95)
                qps_str = f"{qps:.1f}" if isinstance(qps, (int, float)) else str(qps)

                lines.append(
                    f"| {platform} | {concurrency} | {qps_str} | {p50_str} | {p95_str} | {reads} | {writes} | {errors} |"
                )

    return "\n".join(lines)


def generate_charts(results: dict, charts_dir: Path) -> list[str]:
    """Generate matplotlib charts and return list of chart file paths."""
    chart_paths = []
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        logger.warning("matplotlib not available, skipping chart generation.")
        return chart_paths

    charts_dir.mkdir(parents=True, exist_ok=True)
    platforms = sorted(results.keys())
    colors = plt.cm.Set2(np.linspace(0, 1, len(platforms)))

    # --- Chart 1: Traversal latency comparison (p50) ---
    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(3)
    width = 0.15
    for i, platform in enumerate(platforms):
        vals = []
        for hop in ["1_hop", "2_hop", "3_hop"]:
            v = _metric_val(results[platform], "traversal", hop, "p50_ms")
            vals.append(float(v) if v != "—" else 0)
        ax.bar(x + i * width, vals, width, label=platform, color=colors[i])

    ax.set_xlabel("Hop Depth")
    ax.set_ylabel("p50 Latency (ms)")
    ax.set_title("Traversal Latency Comparison (p50)")
    ax.set_xticks(x + width * (len(platforms) - 1) / 2)
    ax.set_xticklabels(["1-hop", "2-hop", "3-hop"])
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    path = charts_dir / "traversal_latency_p50.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    chart_paths.append(str(path))

    # --- Chart 2: Traversal latency comparison (p95) ---
    fig, ax = plt.subplots(figsize=(10, 6))
    for i, platform in enumerate(platforms):
        vals = []
        for hop in ["1_hop", "2_hop", "3_hop"]:
            v = _metric_val(results[platform], "traversal", hop, "p95_ms")
            vals.append(float(v) if v != "—" else 0)
        ax.bar(x + i * width, vals, width, label=platform, color=colors[i])

    ax.set_xlabel("Hop Depth")
    ax.set_ylabel("p95 Latency (ms)")
    ax.set_title("Traversal Latency Comparison (p95)")
    ax.set_xticks(x + width * (len(platforms) - 1) / 2)
    ax.set_xticklabels(["1-hop", "2-hop", "3-hop"])
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    path = charts_dir / "traversal_latency_p95.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    chart_paths.append(str(path))

    # --- Chart 3: Ingest throughput ---
    fig, ax = plt.subplots(figsize=(10, 6))
    node_rates = []
    rel_rates = []
    for platform in platforms:
        load = _safe_get(results[platform], "load", default={})
        node_rates.append(load.get("nodes_per_second", 0) if isinstance(load, dict) else 0)
        rel_rates.append(load.get("relationships_per_second", 0) if isinstance(load, dict) else 0)

    x = np.arange(len(platforms))
    ax.bar(x - 0.2, node_rates, 0.35, label="Nodes/sec", color="#4C78A8")
    ax.bar(x + 0.2, rel_rates, 0.35, label="Rels/sec", color="#F58518")
    ax.set_xlabel("Platform")
    ax.set_ylabel("Throughput (items/sec)")
    ax.set_title("Data Ingest Throughput")
    ax.set_xticks(x)
    ax.set_xticklabels(platforms, rotation=30, ha="right")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    path = charts_dir / "ingest_throughput.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    chart_paths.append(str(path))

    # --- Chart 4: Lookup latency comparison ---
    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(2)
    for i, platform in enumerate(platforms):
        vals = []
        for metric in ["point_lookup", "filtered_lookup"]:
            v = _metric_val(results[platform], "lookup", metric, "p50_ms")
            vals.append(float(v) if v != "—" else 0)
        ax.bar(x + i * width, vals, width, label=platform, color=colors[i])

    ax.set_xlabel("Lookup Type")
    ax.set_ylabel("p50 Latency (ms)")
    ax.set_title("Lookup Latency Comparison (p50)")
    ax.set_xticks(x + width * (len(platforms) - 1) / 2)
    ax.set_xticklabels(["Point Lookup", "Filtered Lookup"])
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    path = charts_dir / "lookup_latency_p50.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    chart_paths.append(str(path))

    # --- Chart 5: Mixed workload QPS by concurrency ---
    fig, ax = plt.subplots(figsize=(10, 6))
    for i, platform in enumerate(platforms):
        mixed = _safe_get(results[platform], "benchmarks", "mixed_workload", default=None)
        if mixed is None or "error" in (mixed or {}):
            continue
        throughput = mixed.get("throughput", {})
        concurrencies = []
        qps_vals = []
        for key in sorted(throughput.keys()):
            if key.startswith("qps_"):
                c = int(key.replace("qps_", "").replace("_clients", ""))
                concurrencies.append(c)
                qps_vals.append(throughput[key])
        if concurrencies:
            ax.plot(concurrencies, qps_vals, "o-", label=platform, color=colors[i], linewidth=2)

    ax.set_xlabel("Concurrent Clients")
    ax.set_ylabel("Queries Per Second")
    ax.set_title("Mixed Workload: QPS vs Concurrency")
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    path = charts_dir / "mixed_workload_qps.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    chart_paths.append(str(path))

    logger.info(f"Generated {len(chart_paths)} charts in {charts_dir}")
    return chart_paths


def generate_report(results_dir: Path, charts_dir: Path) -> str:
    """Generate the full markdown report."""
    results = load_results(results_dir)

    if not results:
        logger.warning("No results found. Run benchmarks first.")
        return ""

    # Generate charts
    chart_paths = generate_charts(results, charts_dir)

    # Build report sections
    sections = [
        "## Benchmark Results\n",
        generate_ingest_table(results),
        "",
        generate_traversal_table(results),
        "",
        generate_lookup_table(results),
        "",
        generate_aggregation_table(results),
        "",
        generate_mixed_table(results),
    ]

    if chart_paths:
        sections.append("\n### Charts\n")
        for path in chart_paths:
            name = Path(path).stem.replace("_", " ").title()
            sections.append(f"![{name}]({Path(path).name})\n")

    report = "\n".join(sections)

    # Save report snippet
    report_path = results_dir / "report.md"
    with open(report_path, "w") as f:
        f.write(report)
    logger.info(f"Report saved to {report_path}")

    return report


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    parser = argparse.ArgumentParser(description="Generate benchmark report")
    parser.add_argument(
        "--results-dir",
        type=str,
        default=str(PROJECT_ROOT / "results"),
    )
    parser.add_argument(
        "--charts-dir",
        type=str,
        default=str(PROJECT_ROOT / "charts"),
    )
    args = parser.parse_args()

    generate_report(Path(args.results_dir), Path(args.charts_dir))


if __name__ == "__main__":
    main()
