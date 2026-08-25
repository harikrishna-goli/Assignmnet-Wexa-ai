import os
import csv
from collections import defaultdict
import numpy as np

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
TXT_FILE = os.path.join(DATA_DIR, "cit-HepTh.txt")
NODES_FILE = os.path.join(DATA_DIR, "nodes.csv")
EDGES_FILE = os.path.join(DATA_DIR, "edges.csv")

def main():
    if not os.path.exists(TXT_FILE):
        print(f"Error: {TXT_FILE} not found. Run download.py first.")
        return

    print(f"Reading {TXT_FILE}...")
    nodes = set()
    edges = []
    out_degree = defaultdict(int)

    with open(TXT_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) >= 2:
                src, dst = int(parts[0]), int(parts[1])
                nodes.add(src)
                nodes.add(dst)
                edges.append((src, dst))
                out_degree[src] += 1

    print("Generating node properties...")
    categories = ['hep-th', 'hep-ph', 'hep-lat', 'gr-qc', 'astro-ph']
    
    with open(NODES_FILE, "w", newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["id", "year", "category", "citation_count"])
        for node_id in sorted(nodes):
            year = 1992 + (node_id % 12)
            category = categories[node_id % 5]
            citation_count = out_degree[node_id]
            writer.writerow([node_id, year, category, citation_count])
            
    with open(EDGES_FILE, "w", newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["source", "target"])
        for edge in edges:
            writer.writerow(edge)
            
    print("Dataset statistics:")
    print(f"Node count: {len(nodes)}")
    print(f"Edge count: {len(edges)}")
    
    degrees = list(out_degree.values())
    if degrees:
        print(f"Max out-degree: {np.max(degrees)}")
        print(f"Mean out-degree: {np.mean(degrees):.2f}")
    else:
        print("No edges found.")

if __name__ == "__main__":
    main()
