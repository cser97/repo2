"""Row-level Data Quality Contract validator with quarantine (DLQ) routing."""

from typing import Any, Dict, List, Set, Tuple
from .models import ColumnSpec, PipelineConfig


def _cast_value(raw: Any, spec: ColumnSpec) -> Tuple[bool, Any]:
    if raw is None or str(raw).strip() == "":
        return (spec.nullable, None)
    s = str(raw).strip()
    try:
        if spec.dtype == "int":
            return True, int(s)
        if spec.dtype == "float":
            return True, float(s)
        if spec.dtype == "bool":
            if s.lower() in ("true", "1", "yes"):
                return True, True
            if s.lower() in ("false", "0", "no"):
                return True, False
            return False, raw
        return True, s
    except ValueError:
        return False, raw


def validate_batch(
    rows: List[Dict[str, Any]],
    config: PipelineConfig,
) -> Dict[str, Any]:
    """
    Validates every incoming row against PK uniqueness, NOT NULL, dtype,
    numeric ranges, and allowed enums. Clean rows pass; failing rows route
    to `quarantine_rows` with exact failure reasons.
    """
    clean_rows: List[Dict[str, Any]] = []
    quarantine_rows: List[Dict[str, Any]] = []
    seen_pks: Set[str] = set()
    rule_violations: Dict[str, int] = {}

    def record(reason: str, reasons: List[str]):
        reasons.append(reason)
        rule_violations[reason] = rule_violations.get(reason, 0) + 1

    for idx, raw_row in enumerate(rows, start=1):
        reasons: List[str] = []
        typed_row: Dict[str, Any] = {}

        for spec in config.columns:
            ok, val = _cast_value(raw_row.get(spec.name), spec)
            if not ok:
                rule = f"NULL_VIOLATION:{spec.name}" if raw_row.get(spec.name) in (None, "") else f"TYPE_ERROR:{spec.name}"
                record(rule, reasons)
                typed_row[spec.name] = raw_row.get(spec.name)
                continue

            typed_row[spec.name] = val
            if val is None:
                continue

            if spec.min_value is not None and isinstance(val, (int, float)) and val < spec.min_value:
                record(f"MIN_RANGE:{spec.name}", reasons)
            if spec.max_value is not None and isinstance(val, (int, float)) and val > spec.max_value:
                record(f"MAX_RANGE:{spec.name}", reasons)
            if spec.allowed_values is not None and str(val) not in spec.allowed_values:
                record(f"ENUM_VIOLATION:{spec.name}", reasons)

        # Primary key uniqueness check
        pk_val = typed_row.get(config.primary_key)
        if pk_val is not None and str(pk_val).strip() != "":
            pk_str = str(pk_val)
            if pk_str in seen_pks:
                record(f"DUPLICATE_PK:{config.primary_key}", reasons)
            else:
                seen_pks.add(pk_str)

        if reasons:
            quarantine_rows.append({"row_number": idx, "reasons": reasons, "raw_row": raw_row})
        else:
            clean_rows.append(typed_row)

    total = len(rows)
    valid = len(clean_rows)
    quality_score_pct = round((valid / total) * 100.0, 2) if total > 0 else 100.0

    return {
        "total_rows": total,
        "valid_rows": valid,
        "quarantined_rows": len(quarantine_rows),
        "quality_score_pct": quality_score_pct,
        "sla_passed": quality_score_pct >= config.min_quality_score_pct,
        "rule_violations": rule_violations,
        "clean_rows": clean_rows,
        "quarantine_rows": quarantine_rows,
    }
