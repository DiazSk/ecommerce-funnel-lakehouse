"""YAML keeps the last of two repeated keys without a word, so check for them."""

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent


class UniqueKeys(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        keys = [self.construct_object(k) for k, _ in node.value]
        repeated = sorted({k for k in keys if keys.count(k) > 1})
        assert not repeated, f"repeated {repeated} in the block at {node.start_mark}"
        return super().construct_mapping(node, deep)


@pytest.mark.parametrize("name", ["databricks.yml", "resources/rees46.yml"])
def test_no_repeated_keys(name):
    yaml.load((ROOT / name).read_text(), UniqueKeys)


def test_only_the_download_retries():
    job = yaml.safe_load((ROOT / "resources/rees46.yml").read_text())
    tasks = job["resources"]["jobs"]["rees46_pipeline"]["tasks"]
    assert [t["task_key"] for t in tasks if "max_retries" in t] == ["ingest"]
    assert all("timeout_seconds" in t for t in tasks)
