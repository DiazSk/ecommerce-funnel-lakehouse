import gzip
import sys
from pathlib import Path

import pytest

import ingest_task
import transform_task
from tests.test_transform import HEADER, ROW


def gz_url(tmp_path, data: bytes) -> str:
    source = tmp_path / "source.csv.gz"
    source.write_bytes(data)
    return source.as_uri()


def test_fetch_csv_decompresses_the_download(tmp_path):
    csv = tmp_path / "2019-Oct.csv"

    ingest_task.fetch_csv(gz_url(tmp_path, gzip.compress(b"a,b\n1,2\n")), csv)

    assert csv.read_text() == "a,b\n1,2\n"


def corrupt(data: bytes) -> bytes:
    middle = len(data) // 2
    return data[:middle] + bytes([data[middle] ^ 0xFF]) + data[middle + 1 :]


@pytest.mark.parametrize("damage", [lambda data: data[:-20], corrupt])
def test_fetch_csv_leaves_nothing_behind_when_the_download_is_damaged(tmp_path, damage):
    # Truncated, or complete with one bad byte. Neither may leave a CSV, or the
    # next run would load a short or wrong month as if it were whole.
    csv = tmp_path / "2019-Oct.csv"
    data = gzip.compress(bytes(range(256)) * 400, compresslevel=0)

    with pytest.raises(RuntimeError, match="re-run to try again"):
        ingest_task.fetch_csv(gz_url(tmp_path, damage(data)), csv)

    assert [p.name for p in tmp_path.iterdir()] == ["source.csv.gz"]


def test_ingest_skips_a_month_already_in_the_volume(tmp_path, monkeypatch):
    (tmp_path / "2019-Oct.csv").write_text("already here\n")
    monkeypatch.setattr(ingest_task, "fetch_csv", None)  # would fail if called

    ingest_task.main(["--month", "2019-10", "--volume-dir", str(tmp_path)])


def task_args(volume_dir, table, audit, month="2019-10"):
    return [
        *("--month", month, "--volume-dir", str(volume_dir)),
        *("--table", table, "--audit-table", audit, "--run-id", "run-1"),
    ]


def test_transform_task_keeps_landing_file_when_load_does_not_reconcile(
    spark, tmp_path, table, monkeypatch
):
    landing = tmp_path / "2019-Oct.csv"
    landing.write_text(f"{HEADER}\n{ROW}\n")
    monkeypatch.setattr(transform_task, "write_month", lambda *args: 7)

    with pytest.raises(ValueError, match="does not reconcile"):
        transform_task.main(task_args(tmp_path, table, f"{table}_audit"))

    assert landing.exists()
    assert not spark.catalog.tableExists(f"{table}_audit")


def test_transform_task_loads_month_and_removes_landing_file(spark, tmp_path, table):
    (tmp_path / "2019-Oct.csv").write_text(f"{HEADER}\n{ROW}\n{ROW}\n")
    audit = f"{table}_audit"

    transform_task.main(task_args(tmp_path, table, audit))

    assert spark.table(table).count() == 1
    load = spark.table(audit).first()
    spark.sql(f"DROP TABLE {audit}")
    assert (load.month, load.run_id) == ("2019-10", "run-1")
    assert (load.rows_read, load.duplicates_dropped, load.rows_written) == (2, 1, 1)
    assert load.loaded_at is not None
    assert not (tmp_path / "2019-Oct.csv").exists()


def test_transform_task_rejects_unknown_month(tmp_path, table):
    with pytest.raises(SystemExit):
        transform_task.main(task_args(tmp_path, table, "audit", month="2019-9"))


@pytest.mark.parametrize("script", ["ingest_task.py", "transform_task.py"])
def test_task_scripts_import_siblings_when_run_without___file__(script, monkeypatch):
    # Databricks' serverless runner exec()s the task file without __file__
    # (sys.argv[0] is the script path), so the sibling import must not need it.
    path = Path(__file__).resolve().parents[1] / "src" / script
    monkeypatch.setattr(sys, "argv", [str(path)])
    monkeypatch.setattr(sys, "path", [p for p in sys.path if not p.endswith("/src")])
    monkeypatch.delitem(sys.modules, "rees46_transform", raising=False)

    exec(compile(path.read_text(), str(path), "exec"), {"__name__": "task"})
