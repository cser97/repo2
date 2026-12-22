"""CLI runner for the Metadata-Driven Dynamic Ingestion & Data Quality Framework."""

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List

from .ingestion_engine import _read_csv_batch, load_config, run_pipeline
from .quality_gate import validate_batch
from .reconciliation import build_lineage_record
from .schema_drift import detect_schema_drift


def _dry_run(base_dir: Path, pipeline_cfg) -> Dict[str, Any]:
    """Validates schema drift & quality rules without mutating DuckDB or writing DLQ."""
    cols, rows = _read_csv_batch(base_dir / pipeline_cfg.source_path)
    drift = detect_schema_drift(cols, rows, pipeline_cfg.columns)
    gate = validate_batch(rows, pipeline_cfg)
    return {
        "pipeline_id": pipeline_cfg.pipeline_id,
        "mode": "dry-run",
        "drift": drift,
        "total_rows": gate["total_rows"],
        "valid_rows": gate["valid_rows"],
        "quarantined_rows": gate["quarantined_rows"],
        "quality_score_pct": gate["quality_score_pct"],
        "sla_passed": gate["sla_passed"],
        "rule_violations": gate["rule_violations"],
        "lineage": build_lineage_record(pipeline_cfg),
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run declarative DuckDB ingestion pipelines.")
    parser.add_argument("--config", default="config/pipelines.json", help="Path to pipelines JSON.")
    parser.add_argument("--pipeline", default=None, help="Run a single pipeline_id only.")
    parser.add_argument("--dry-run", action="store_true", help="Check drift & quality without loading DuckDB.")
    parser.add_argument("--report", default=None, help="Optional output path to save JSON scorecard.")
    args = parser.parse_args(argv)

    base_dir = Path(__file__).resolve().parent
    cfg_path = Path(args.config) if Path(args.config).is_absolute() else base_dir / args.config
    fw = load_config(cfg_path)

    selected = [fw.get_pipeline(args.pipeline)] if args.pipeline else fw.pipelines
    results = [
        _dry_run(base_dir, p)
        if args.dry_run
        else run_pipeline(p, base_dir=base_dir, db_path=fw.database_path, quarantine_dir=fw.quarantine_dir)
        for p in selected
    ]

    output = json.dumps(results, indent=2)
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(output, encoding="utf-8")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
