"""T1: the synthetic scheduling app that the E2E sessions read (`tests/e2e/hermetic.py` gives its role the read
grants of `ds_xray`). The x-ray that this seed was written for left in the reset of v0.0.1 (2026-12-08); the seed
stays, with its names, and this test is what seeds it on every T1 run."""
from __future__ import annotations

import pytest

from tests.t1.conftest import XRAY_ROLE

pytestmark = pytest.mark.t1


def test_the_synthetic_app_is_seeded_and_its_read_role_reads_and_cannot_write(xray_pg):
    read = xray_pg.run("SELECT count(*) > 0 FROM xray_t1.customers", env=XRAY_ROLE)
    assert read.returncode == 0 and read.stdout.strip() == "t", read.stderr
    write = xray_pg.run("DELETE FROM xray_t1.customers WHERE false", env=XRAY_ROLE)
    assert write.returncode != 0 and "permission denied" in write.stderr, "the role the E2E copies its grants from only reads"
