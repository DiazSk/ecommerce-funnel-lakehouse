import sys
import zipfile
from pathlib import Path

import pytest

import ingest_task
import transform_task
from tests.test_transform import HEADER, ROW


def test_locate_csv_unzips_kaggle_archive(tmp_path):
    with zipfile.ZipFile(tmp_path / "2019-Oct.csv.zip", "w") as z:
        z.writestr("2019-Oct.csv", "a,b\n1,2\n")

    path = ingest_task.locate_csv(tmp_path, "2019-Oct.csv")

    assert path == tmp_path / "2019-Oct.csv"
    assert path.read_text() == "a,b\n1,2\n"


def test_locate_csv_reuses_existing_csv(tmp_path):
    (tmp_path / "2019-Oct.csv").write_text("already here\n")

    assert ingest_task.locate_csv(tmp_path, "2019-Oct.csv").read_text() == (
        "already here\n"
    )


def test_locate_csv_fails_clearly_when_nothing_downloaded(tmp_path):
    with pytest.raises(FileNotFoundError, match="2019-Oct.csv"):
        ingest_task.locate_csv(tmp_path, "2019-Oct.csv")


def test_locate_csv_removes_corrupt_zip(tmp_path):
    archive = tmp_path / "2019-Oct.csv.zip"
    archive.write_bytes(b"PK\x03\x04 truncated download")

    with pytest.raises(RuntimeError, match="re-run to download again"):
        ingest_task.locate_csv(tmp_path, "2019-Oct.csv")

    assert not archive.exists()


def task_args(volume_dir, table, audit, month="2019-10"):
    return [
        *("--month", month, "--volume-dir", str(volume_dir)),
        *("--table", table, "--audit-table", audit, "--run-id", "run-1"),
    ]


def test_transform_task_keeps_landing_files_when_load_does_not_reconcile(
    spark, tmp_path, table, monkeypatch
):
    landing = tmp_path / "2019-Oct.csv"
    landing.write_text(f"{HEADER}\n{ROW}\n")
    monkeypatch.setattr(transform_task, "write_month", lambda *args: 7)

    with pytest.raises(ValueError, match="does not reconcile"):
        transform_task.main(task_args(tmp_path, table, f"{table}_audit"))

    assert landing.exists()
    assert not spark.catalog.tableExists(f"{table}_audit")


def test_transform_task_loads_month_and_removes_landing_files(spark, tmp_path, table):
    (tmp_path / "2019-Oct.csv").write_text(f"{HEADER}\n{ROW}\n{ROW}\n")
    (tmp_path / "2019-Oct.csv.zip").write_bytes(b"archive")
    audit = f"{table}_audit"

    transform_task.main(task_args(tmp_path, table, audit))

    assert spark.table(table).count() == 1
    load = spark.table(audit).first()
    spark.sql(f"DROP TABLE {audit}")
    assert (load.month, load.run_id) == ("2019-10", "run-1")
    assert (load.rows_read, load.duplicates_dropped, load.rows_written) == (2, 1, 1)
    assert load.loaded_at is not None
    assert not (tmp_path / "2019-Oct.csv").exists()
    assert not (tmp_path / "2019-Oct.csv.zip").exists()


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


def test_locate_csv_leaves_no_partial_csv_when_extraction_fails(tmp_path):
    # Valid zip structure, corrupted member bytes: extraction fails at the CRC
    # check after writing data. A partial CSV must not survive, or the next
    # run would load a short month as if it were complete.
    archive = tmp_path / "2019-Oct.csv.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as z:
        z.writestr("2019-Oct.csv", "x" * 100_000)
    data = bytearray(archive.read_bytes())
    data[50_000] ^= 0xFF
    archive.write_bytes(bytes(data))

    with pytest.raises(RuntimeError, match="re-run to download again"):
        ingest_task.locate_csv(tmp_path, "2019-Oct.csv")

    assert not (tmp_path / "2019-Oct.csv").exists()
    assert not archive.exists()
