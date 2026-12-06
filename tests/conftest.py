import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from analysis import data as D
from tests.synthetic import make

ROOT = Path(__file__).resolve().parents[1]


def dbt_build(csv: Path, warehouse: Path) -> subprocess.CompletedProcess:
    dbt = shutil.which("dbt") or str(Path(sys.executable).parent / "dbt")
    env = {**os.environ, "HILLSTROM_CSV": str(csv), "WAREHOUSE_PATH": str(warehouse)}
    return subprocess.run([dbt, "build", "--profiles-dir", ".", "--target-path", str(warehouse.parent / "target"),
                           "--log-path", str(warehouse.parent / "logs")],
                          cwd=ROOT, env=env, capture_output=True, text=True)


@pytest.fixture(scope="session")
def synthetic_warehouse(tmp_path_factory):
    d = tmp_path_factory.mktemp("wh")
    make().to_csv(d / "synthetic.csv", index=False)
    res = dbt_build(d / "synthetic.csv", d / "wh.duckdb")
    assert res.returncode == 0, res.stdout[-3000:]
    return d / "wh.duckdb"


@pytest.fixture(scope="session")
def df(synthetic_warehouse):
    return D.load(synthetic_warehouse)
