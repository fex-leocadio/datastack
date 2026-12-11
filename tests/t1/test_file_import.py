"""T1: the file route by local copy (D40) and the BR locale probe (D23, F14)."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

import duckdb
import pytest

pytestmark = pytest.mark.t1

RECIPE = ["-safe", "-readonly", "-no-init", "-csv"]
BR_CSV = "descrição;valor;data\nCafé;1.234,50;09/11/2026\nPão;2.500,00;10/11/2026\n"
DIALECT = {"delim": ";", "quote": '"', "escape": '"', "header": True, "encoding": "latin-1", "decimal_separator": ",", "dateformat": "%d/%m/%Y"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def import_file(src: Path, target: Path, dialect: dict) -> None:
    """What the connect section does on import (D40): all_varchar, explicit dialect and encoding, _ds_sources with stat and sha256."""
    con = duckdb.connect(str(target))
    st = src.stat()
    con.execute("CREATE OR REPLACE TABLE _ds_sources (source_path VARCHAR, size_bytes BIGINT, mtime_ns BIGINT, sha256 VARCHAR, imported_at TIMESTAMP, dialect_json VARCHAR)")
    con.execute("INSERT INTO _ds_sources VALUES (?, ?, ?, ?, now(), ?)", [str(src), st.st_size, st.st_mtime_ns, sha256(src), json.dumps(dialect)])
    con.execute(
        "CREATE OR REPLACE TABLE data AS SELECT * FROM read_csv(?, all_varchar=true, delim=?, quote=?, escape=?, header=?, encoding=?)",
        [str(src), dialect["delim"], dialect["quote"], dialect["escape"], dialect["header"], dialect["encoding"]],
    )
    con.close()


def needs_reimport(src: Path, target: Path) -> bool:
    con = duckdb.connect(str(target), read_only=True)
    size, mtime = con.execute("SELECT size_bytes, mtime_ns FROM _ds_sources WHERE source_path = ?", [str(src)]).fetchone()
    con.close()
    st = src.stat()
    return (st.st_size, st.st_mtime_ns) != (size, mtime)


@pytest.fixture
def project(tmp_path):
    src = tmp_path / "vendas.csv"
    src.write_bytes(BR_CSV.encode("latin-1"))
    (tmp_path / ".datastack/local").mkdir(parents=True)
    return tmp_path


def test_naive_read_is_noisy_on_latin1_and_silently_wrong_on_br_thousands_f14(project, tmp_path):
    """F14, both halves: Latin-1 without encoding fails loudly; a UTF-8 file with 1.234 is read as 1.234 without any error."""
    src = project / "vendas.csv"
    con = duckdb.connect()
    with pytest.raises(duckdb.Error):
        con.execute(f"SELECT * FROM read_csv('{src}')").fetchall()
    utf8 = tmp_path / "vendas-utf8.csv"
    utf8.write_text("valor\n1.234\n2.500\n", encoding="utf-8")
    total, typ = con.execute(f"SELECT sum(valor), typeof(min(valor)) FROM read_csv('{utf8}')").fetchone()
    assert typ != "VARCHAR" and float(total) == pytest.approx(3.734), "silent: the thousands separator became a decimal point, no error"
    # The explicit import keeps the text and the sum comes out right (3734).
    fixed = con.execute(f"SELECT sum(CAST(replace(valor, '.', '') AS INTEGER)) FROM read_csv('{utf8}', all_varchar=true)").fetchone()[0]
    assert fixed == 3734


def test_import_then_locked_probe_then_reimport_on_change(project, duckdb_cli, agent_env):
    src = project / "vendas.csv"
    target = project / ".datastack/local/vendas.duckdb"
    import_file(src, target, DIALECT)

    # Probe with the locked recipe over the copy; the sentinel carries _src_sha256 (D40).
    sql = ("WITH _w AS (SELECT count(*) AS _n_window FROM data), "
           "_s AS (SELECT sha256 AS _src_sha256 FROM _ds_sources LIMIT 1), "
           "_r AS (SELECT sum(CAST(replace(replace(valor, '.', ''), ',', '.') AS DECIMAL(18,2))) AS total, "
           "       count(*) FILTER (WHERE try_strptime(data, '%d/%m/%Y') IS NULL) AS bad_dates FROM data) "
           "SELECT _w._n_window, count(*) OVER () AS _n_rows, _s._src_sha256, _r.* FROM _w, _s LEFT JOIN _r ON TRUE LIMIT 50")
    r = subprocess.run([duckdb_cli, *RECIPE, ".datastack/local/vendas.duckdb", "-c", sql], cwd=project, capture_output=True, text=True, timeout=60, env=agent_env)
    assert r.returncode == 0, r.stderr
    header, row = r.stdout.strip().splitlines()
    assert header == "_n_window,_n_rows,_src_sha256,total,bad_dates"
    n_window, n_rows, src_sha, total, bad_dates = row.split(",")
    assert (n_window, n_rows, bad_dates) == ("2", "1", "0")
    assert src_sha == sha256(src), "the sentinel carries the sha256 of the imported source"
    assert total == "3734.50", "D23: explicit BR format gives 3.734,50, not 3,734"

    # The copy is read-only under the recipe.
    r = subprocess.run([duckdb_cli, *RECIPE, ".datastack/local/vendas.duckdb", "-c", "DELETE FROM data"], cwd=project, capture_output=True, text=True, timeout=60)
    assert r.returncode != 0 and "read-only" in r.stderr.lower()

    # The header kept its accent through the explicit encoding; no silent cast on import.
    con = duckdb.connect(str(target), read_only=True)
    assert [c[0] for c in con.execute("DESCRIBE data").fetchall()] == ["descrição", "valor", "data"]
    assert con.execute("SELECT typeof(valor) FROM data LIMIT 1").fetchone()[0] == "VARCHAR"
    con.close()

    # Unchanged file: no reimport. Edited file: stat diverges, reimport (one approval), old sha expired.
    assert needs_reimport(src, target) is False
    src.write_bytes((BR_CSV + "Leite;10,00;11/11/2026\n").encode("latin-1"))
    os.utime(src, None)
    assert needs_reimport(src, target) is True
    import_file(src, target, DIALECT)
    con = duckdb.connect(str(target), read_only=True)
    assert con.execute("SELECT count(*) FROM data").fetchone()[0] == 3
    assert con.execute("SELECT sha256 FROM _ds_sources").fetchone()[0] == sha256(src) != src_sha
    con.close()


def test_import_keeps_a_date_ambiguous_until_the_format_probe(project):
    """D23: 09/11/2026 is ambiguous (dd/mm or mm/dd). all_varchar keeps the text; the format probe decides."""
    src = project / "vendas.csv"
    target = project / ".datastack/local/vendas.duckdb"
    import_file(src, target, DIALECT)
    con = duckdb.connect(str(target), read_only=True)
    raw = con.execute("SELECT data FROM data ORDER BY data").fetchall()
    assert raw == [("09/11/2026",), ("10/11/2026",)]
    dmy = con.execute("SELECT count(*) FROM data WHERE try_strptime(data, '%d/%m/%Y') IS NOT NULL").fetchone()[0]
    mdy = con.execute("SELECT count(*) FROM data WHERE try_strptime(data, '%m/%d/%Y') IS NOT NULL").fetchone()[0]
    assert dmy == 2 and mdy == 2, "both formats parse every row (no day above 12): ambiguous without the probe = NEEDS_CONTEXT"
    con.close()
