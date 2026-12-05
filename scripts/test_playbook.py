"""
Headless validation script for all Playbook notebooks.
Executes code cells sequentially and verifies zero runtime errors.
"""

import json
import io
import contextlib
import os
import sys

NOTEBOOKS = [
    # SQL Curriculum
    "notebooks/sql/archive/01_ddl_dml_and_indexing.ipynb",
    "notebooks/sql/archive/02_queries_joins_aggregations.ipynb",
    "notebooks/sql/archive/03_subqueries_ctes_window_functions.ipynb",
    "notebooks/sql/archive/04_lakehouse_duckdb_patterns.ipynb",
    # Python Curriculum
    "notebooks/python/archive/01_core_syntax_and_structures.ipynb",
    "notebooks/python/archive/02_control_flow_and_functions.ipynb",
    "notebooks/python/archive/03_io_concurrency_and_regex.ipynb",
    "notebooks/python/archive/04_pandas_for_data_engineering.ipynb",
    # Microsoft Fabric Curriculum
    "notebooks/fabric/archive/01_fabric_ddl_and_ingestion.ipynb",
    "notebooks/fabric/archive/02_fabric_transformations_scd_and_cdc.ipynb",
    "notebooks/fabric/archive/03_fabric_delta_tuning_and_governance.ipynb",
    "notebooks/fabric/archive/04_fabric_runtime_orchestration_and_utilities.ipynb"
]

try:
    import pytest
    has_pytest = True
except ImportError:
    has_pytest = False

if has_pytest:
    @pytest.mark.parametrize("nb_rel_path", NOTEBOOKS)
    def test_notebook(nb_rel_path: str):
        _run_notebook_test(nb_rel_path)
else:
    def test_notebook(nb_rel_path: str):
        _run_notebook_test(nb_rel_path)

def _run_notebook_test(nb_rel_path: str):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(script_dir)
    full_path = os.path.join(root_dir, nb_rel_path)

    print(f"Running validation on: {nb_rel_path}...")
    with open(full_path, "r", encoding="utf-8") as f:
        nb = json.load(f)

    ns = {}
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    for idx, cell in enumerate(code_cells):
        code = "".join(cell["source"])
        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
                exec(code, ns)
        except Exception as e:
            print(f"FAILED on cell {idx + 1} of {nb_rel_path}: {e}")
            sys.exit(1)

    print(f"PASSED {len(code_cells)} code cells in {nb_rel_path}.\n")

if __name__ == "__main__":
    print("=== Starting Data Engineering Playbook Notebook Verification ===\n")
    for nb in NOTEBOOKS:
        test_notebook(nb)
    print("All playbook notebooks executed and verified successfully!")
