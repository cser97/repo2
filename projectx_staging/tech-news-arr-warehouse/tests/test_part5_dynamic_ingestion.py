"""Comprehensive pytest suite for Part 5: Metadata-Driven Dynamic Ingestion Framework."""

import json
from pathlib import Path

import pytest

from part5_dynamic_ingestion_framework.cli import main
from part5_dynamic_ingestion_framework.ingestion_engine import load_config, run_pipeline
from part5_dynamic_ingestion_framework.models import ColumnSpec, PipelineConfig
from part5_dynamic_ingestion_framework.quality_gate import validate_batch
from part5_dynamic_ingestion_framework.schema_drift import detect_schema_drift

PART5_ROOT = Path(__file__).resolve().parent.parent / "part5_dynamic_ingestion_framework"


def test_load_config_validates_pipelines():
    cfg = load_config(PART5_ROOT / "config" / "pipelines.json")
    assert len(cfg.pipelines) == 2
    assert cfg.get_pipeline("orders_daily").target_table == "silver_orders"


def test_load_config_unknown_pipeline_raises():
    cfg = load_config(PART5_ROOT / "config" / "pipelines.json")
    with pytest.raises(KeyError):
        cfg.get_pipeline("does_not_exist")


def test_schema_drift_detects_added_and_type_mismatch():
    contract = [
        ColumnSpec(name="customer_id", dtype="str", nullable=False),
        ColumnSpec(name="tier", dtype="str", nullable=False),
        ColumnSpec(name="age", dtype="int", nullable=True),
    ]
    rows = [{"customer_id": "C1", "tier": "pro", "age": "thirty", "bonus": "x"}]
    drift = detect_schema_drift(["customer_id", "tier", "age", "bonus"], rows, contract)
    assert drift["has_any_drift"] is True
    assert drift["has_breaking_drift"] is True
    assert drift["added_columns"] == ["bonus"]
    assert len(drift["type_mismatches"]) == 1
    assert drift["type_mismatches"][0]["column"] == "age"


def test_schema_drift_detects_missing_required_column():
    contract = [
        ColumnSpec(name="id", dtype="str", nullable=False),
        ColumnSpec(name="email", dtype="str", nullable=False),
    ]
    drift = detect_schema_drift(["id"], [{"id": "1"}], contract)
    assert drift["has_breaking_drift"] is True
    assert drift["missing_required"] == ["email"]


def test_quality_gate_routes_all_rule_violations():
    cfg = PipelineConfig(
        pipeline_id="t",
        source_path="x.csv",
        target_table="t",
        primary_key="id",
        min_quality_score_pct=50.0,
        columns=[
            ColumnSpec(name="id", dtype="str", nullable=False),
            ColumnSpec(name="amt", dtype="float", nullable=False, min_value=1.0, max_value=100.0),
            ColumnSpec(name="st", dtype="str", nullable=False, allowed_values=["ok", "fail"]),
        ],
    )
    rows = [
        {"id": "1", "amt": "10.5", "st": "ok"},       # valid
        {"id": "1", "amt": "20.0", "st": "ok"},       # duplicate PK
        {"id": "2", "amt": "-5", "st": "ok"},         # min range
        {"id": "3", "amt": "10", "st": "weird"},      # enum
        {"id": "", "amt": "10", "st": "ok"},          # null PK
        {"id": "4", "amt": "abc", "st": "ok"},        # type error
    ]
    res = validate_batch(rows, cfg)
    assert res["valid_rows"] == 1
    assert res["quarantined_rows"] == 5
    assert res["rule_violations"]["DUPLICATE_PK:id"] == 1
    assert res["rule_violations"]["MIN_RANGE:amt"] == 1
    assert res["rule_violations"]["ENUM_VIOLATION:st"] == 1
    assert res["rule_violations"]["NULL_VIOLATION:id"] == 1
    assert res["rule_violations"]["TYPE_ERROR:amt"] == 1
    assert res["sla_passed"] is False


def test_run_pipeline_orders_loads_duckdb_and_quarantines(tmp_path):
    cfg = load_config(PART5_ROOT / "config" / "pipelines.json").get_pipeline("orders_daily")
    res = run_pipeline(
        cfg,
        base_dir=PART5_ROOT,
        db_path=str(tmp_path / "test.duckdb"),
        quarantine_dir=str(tmp_path / "q"),
    )
    # 8 rows in orders_batch.csv: 4 valid (1001, 1002, 1003, 1007), 4 quarantined
    assert res["status"] == "SUCCEEDED_BELOW_SLA"
    assert res["rows_loaded"] == 4
    assert res["quarantined_rows"] == 4
    assert res["target_row_count"] == 4
    assert res["quarantine_file"] is not None
    assert Path(res["quarantine_file"]).exists()

    # Re-run idempotency check: upsert must keep row count at 4
    res2 = run_pipeline(
        cfg,
        base_dir=PART5_ROOT,
        db_path=str(tmp_path / "test.duckdb"),
        quarantine_dir=str(tmp_path / "q"),
    )
    assert res2["target_row_count"] == 4


def test_run_pipeline_blocks_on_breaking_schema_drift(tmp_path):
    cfg = load_config(PART5_ROOT / "config" / "pipelines.json").get_pipeline("customers_drift_check")
    res = run_pipeline(
        cfg,
        base_dir=PART5_ROOT,
        db_path=str(tmp_path / "test.duckdb"),
        quarantine_dir=str(tmp_path / "q"),
    )
    assert res["status"] == "BLOCKED_SCHEMA_DRIFT"
    assert res["rows_loaded"] == 0
    assert "unexpected_loyalty_flag" in res["drift"]["added_columns"]


def test_run_pipeline_blocks_unexpected_columns_when_evolution_disabled(tmp_path):
    src = tmp_path / "extra.csv"
    src.write_text("id,name,extra_col\n1,Alice,foo\n", encoding="utf-8")
    cfg = PipelineConfig(
        pipeline_id="strict",
        source_path=str(src),
        target_table="strict_tbl",
        primary_key="id",
        allow_schema_evolution=False,
        columns=[
            ColumnSpec(name="id", dtype="str", nullable=False),
            ColumnSpec(name="name", dtype="str", nullable=False),
        ],
    )
    res = run_pipeline(cfg, base_dir=tmp_path, db_path=str(tmp_path / "db.duckdb"), quarantine_dir=tmp_path / "q")
    assert res["status"] == "BLOCKED_UNEXPECTED_COLUMNS"
    assert res["drift"]["added_columns"] == ["extra_col"]


def test_reconciliation_and_lineage_returned(tmp_path):
    cfg = load_config(PART5_ROOT / "config" / "pipelines.json").get_pipeline("orders_daily")
    res = run_pipeline(
        cfg,
        base_dir=PART5_ROOT,
        db_path=str(tmp_path / "recon.duckdb"),
        quarantine_dir=str(tmp_path / "q"),
    )
    assert res["reconciliation"]["reconciled"] is True
    assert res["reconciliation"]["count_balanced"] is True
    assert res["reconciliation"]["sum_check"]["checked"] is True
    assert res["reconciliation"]["sum_check"]["balanced"] is True
    assert res["lineage"]["target_table"] == "silver_orders"
    assert len(res["lineage"]["columns"]) == 4


def test_cli_dry_run_writes_report_without_db_mutation(tmp_path):
    report = tmp_path / "scorecard.json"
    rc = main(["--pipeline", "orders_daily", "--dry-run", "--report", str(report)])
    assert rc == 0
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload[0]["mode"] == "dry-run"
    assert payload[0]["valid_rows"] == 4
    assert payload[0]["quarantined_rows"] == 4
