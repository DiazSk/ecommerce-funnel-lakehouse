"""Databricks job task 1: stream one month of REES46 into the landing volume.

A historical backfill replay: the job is triggered manually per month. The
source is the dataset author's own host, so no account or credential is needed.
Skips the download if the month's CSV is already in the volume.
"""

import argparse
import gzip
import os
import shutil
import sys
import urllib.request
import zlib
from pathlib import Path

# Sibling import. Databricks' serverless runner exec()s this file without
# __file__; sys.argv[0] is then the script path.
_here = os.path.dirname(os.path.abspath(globals().get("__file__", sys.argv[0])))
sys.path.insert(0, _here)

from rees46_transform import MONTH_FILES  # noqa: E402

SOURCE = "https://data.rees46.com/datasets/marketplace"


def fetch_csv(url: str, csv: Path) -> None:
    """Download a .csv.gz and write it, decompressed, to csv.

    Writes to a temporary name and renames only when complete. gzip checks the
    length and checksum at the end of the stream, so a dropped connection or a
    corrupt byte raises, and a re-run never loads a partial month as whole.
    """
    partial = csv.with_name(csv.name + ".partial")
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            with gzip.open(response) as src, open(partial, "wb") as dst:
                shutil.copyfileobj(src, dst, length=16 * 1024 * 1024)
    except (OSError, EOFError, zlib.error) as e:
        partial.unlink(missing_ok=True)
        raise RuntimeError(f"download of {url} failed; re-run to try again") from e
    os.replace(partial, csv)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True, choices=sorted(MONTH_FILES))
    parser.add_argument("--volume-dir", required=True)
    args = parser.parse_args(argv)

    csv = Path(args.volume_dir) / MONTH_FILES[args.month]
    if not csv.exists():
        fetch_csv(f"{SOURCE}/{csv.name}.gz", csv)
    print(f"{args.month}: {csv} ({csv.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
