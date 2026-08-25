"""Download and extract SNAP cit-HepTh dataset with integrity validation."""

import gzip
import logging
import os
import shutil
import sys
import requests

logger = logging.getLogger(__name__)

URL = "https://snap.stanford.edu/data/cit-HepTh.txt.gz"
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
GZ_FILE = os.path.join(DATA_DIR, "cit-HepTh.txt.gz")
TXT_FILE = os.path.join(DATA_DIR, "cit-HepTh.txt")


def is_valid_gzip(filepath: str) -> bool:
    """Check if a gzip file is intact and not truncated."""
    if not os.path.exists(filepath):
        return False
    try:
        with gzip.open(filepath, "rb") as f:
            # Read in chunks to verify full stream without loading entire file into memory
            while f.read(65536):
                pass
        return True
    except Exception as e:
        logger.warning(f"Gzip integrity check failed for {filepath}: {e}")
        return False


def download_file(url: str, dest_path: str):
    """Download a file atomically using a temporary file."""
    print(f"Downloading {url} to {dest_path}...")
    tmp_path = dest_path + ".tmp"

    response = requests.get(url, stream=True, timeout=30)
    response.raise_for_status()

    total_bytes = 0
    with open(tmp_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=65536):
            if chunk:
                f.write(chunk)
                total_bytes += len(chunk)

    # Atomic move
    os.replace(tmp_path, dest_path)
    print(f"Download complete ({total_bytes / 1024:.1f} KB).")


def extract_file(gz_path: str, txt_path: str):
    """Extract gzip file to text file atomically."""
    print(f"Extracting {gz_path} to {txt_path}...")
    tmp_path = txt_path + ".tmp"

    with gzip.open(gz_path, "rb") as f_in:
        with open(tmp_path, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)

    os.replace(tmp_path, txt_path)
    print("Extraction complete.")


def main():
    # 1. Ensure gz file exists and is valid
    if not is_valid_gzip(GZ_FILE):
        if os.path.exists(GZ_FILE):
            print(f"Detected corrupted or partial {GZ_FILE}. Re-downloading...")
            os.remove(GZ_FILE)
        download_file(URL, GZ_FILE)
    else:
        print(f"Valid archive {GZ_FILE} already exists. Skipping download.")

    # 2. Extract if not already extracted
    if not os.path.exists(TXT_FILE) or os.path.getsize(TXT_FILE) == 0:
        extract_file(GZ_FILE, TXT_FILE)
    else:
        print(f"File {TXT_FILE} already exists. Skipping extraction.")


if __name__ == "__main__":
    main()
