# Metadata-Driven Dynamic Ingestion & Data Quality Framework

[![Tests](https://img.shields.io/badge/Tests-10%20Passing-brightgreen.svg)](tests/)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Engine](https://img.shields.io/badge/Engine-DuckDB%20%2B%20Pydantic%20v2-yellow.svg)](src/)

Config-driven, zero-cloud ingestion framework that loads CSV batches into **DuckDB** using declarative JSON data contracts — with automated **schema drift detection**, **row-level quarantine (DLQ)**, **idempotent upserts**, and **quality SLA scorecards**.

---

## Architecture

```mermaid
flowchart LR
    CFG[/"config/pipelines.json<br/>(Pydantic v2 Contract)"/] --> ENG[["ingestion_engine.py"]]
    CSV[/"Incoming CSV Batch"/] --> ENG
    ENG --> DRF{{"schema_drift.py<br/>Added / Missing / Type Drift"}}
    DRF -->|"Breaking drift"| BLK["BLOCKED_SCHEMA_DRIFT"]
    DRF -->|"Schema OK"| QG{{"quality_gate.py<br/>PK · NOT NULL · Range · Enum"}}
    QG -->|"Invalid rows"| DLQ[("JSONL Quarantine / DLQ")]
    QG -->|"Valid rows"| DB[("DuckDB Target Table<br/>(Idempotent Upsert)")]
```

---

## Structure

```text
dynamic-ingestion-framework/
├── config/pipelines.json           # Declarative sources, schemas, rules & SLA thresholds
├── data/sample/
│   ├── orders_batch.csv            # Mixed valid + bad rows (neg amount, null, bad enum, dup PK)
│   └── customers_drift.csv         # Schema drift demo (unexpected column + type mismatch)
├── src/
│   ├── models.py                   # Pydantic v2 config & contract models
│   ├── schema_drift.py             # Added, missing-required & type-mismatch drift detector
│   ├── quality_gate.py             # Row-level rule engine + DLQ routing + SLA score
│   ├── reconciliation.py           # Source-vs-target count/sum reconciliation & column lineage JSON
│   ├── cli.py                      # CLI runner (--pipeline, --dry-run, --report scorecard)
│   └── ingestion_engine.py         # End-to-end config runner -> DuckDB + JSON scorecard
├── tests/test_framework.py         # 10 automated unit, reconciliation, CLI & integration tests
└── .github/workflows/ci.yml        # GitHub Actions CI (Python 3.10–3.12)
```

---

## Quick Start

```bash
pip install -r requirements.txt
python -m src.cli --dry-run      # Check drift, quality & lineage without touching DuckDB
python -m src.cli --pipeline orders_daily --report report.json
pytest tests/ -v                 # Run automated test suite (10 passing)
```

---

## Resume Highlights

> - **Metadata-Driven Ingestion Framework**: Engineered a config-driven Python/DuckDB ingestion engine validated with Pydantic v2 contracts, supporting idempotent `INSERT OR REPLACE` upserts and declarative SLA thresholds.
> - **Automated Schema Drift & Quarantine (DLQ)**: Implemented pre-load drift checks (blocking missing required columns, unexpected columns, and type mismatches) plus row-level contract enforcement (PK uniqueness, `NOT NULL`, range, enum) with structured JSONL dead-letter quarantining.
