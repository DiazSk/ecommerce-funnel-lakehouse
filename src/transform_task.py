"""Databricks job task 2: landing CSV for one month -> Delta raw_events.

Replaces that month in the table (atomic; rows outside the month fail the
write), records the load in the audit table, then deletes the landing files:
the Delta table is the durable copy.
"""

import argparse
import os
import sys
from pathlib import Path

# Sibling import. Databricks' serverless runner exec()s this file without
# __file__; sys.argv[0] is then the script path.
_here = os.path.dirname(os.path.abspath(globals().get("__file__", sys.argv[0])))
sys.path.insert(0, _here)

from pyspark.sql import SparkSession  # noqa: E402

from rees46_transform import (  # noqa: E402
    MONTH_FILES,
    read_csv,
    record_load,
    transform,
    write_month,
)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True, choices=sorted(MONTH_FILES))
    parser.add_argument("--volume-dir", required=True)
    parser.add_argument("--table", required=True)
    parser.add_argument("--audit-table", required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args(argv)

    spark = SparkSession.builder.getOrCreate()
    csv = Path(args.volume_dir) / MONTH_FILES[args.month]
    raw = read_csv(spark, str(csv))
    rows_written = write_month(transform(raw), args.table, args.month)
    # Raises before the landing files are deleted, so a bad load can be re-run.
    load = record_load(raw, rows_written, args.audit_table, args.month, args.run_id)
    print(f"{args.month}: {load}")

    for landing in (csv, csv.with_name(csv.name + ".zip")):
        landing.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
