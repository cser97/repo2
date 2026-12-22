"""Automated schema drift detection comparing incoming CSV rows against contracts."""

from typing import Any, Dict, List
from .models import ColumnSpec


def _infer_value_type(raw: Any) -> str:
    """Infers primitive logical type for a non-empty CSV string value."""
    s = str(raw).strip()
    if s.lower() in ("true", "false"):
        return "bool"
    try:
        int(s)
        return "int"
    except ValueError:
        pass
    try:
        float(s)
        return "float"
    except ValueError:
        return "str"


def _is_compatible(inferred: str, expected: str) -> bool:
    if inferred == expected:
        return True
    # int values are valid inside float or str columns; float valid inside str
    if expected == "float" and inferred == "int":
        return True
    if expected == "str":
        return True
    return False


def detect_schema_drift(
    incoming_columns: List[str],
    sample_rows: List[Dict[str, Any]],
    contract_columns: List[ColumnSpec],
) -> Dict[str, Any]:
    """
    Compares incoming column names & sampled values against the declared contract.
    Flags added columns, missing required columns, and incompatible type drifts.
    """
    expected_map = {c.name: c for c in contract_columns}
    incoming_set = set(incoming_columns)
    expected_set = set(expected_map.keys())

    added_columns = sorted(incoming_set - expected_set)
    missing_columns = sorted(expected_set - incoming_set)
    missing_required = sorted(
        name for name in missing_columns if not expected_map[name].nullable
    )

    type_mismatches: List[Dict[str, str]] = []
    for col_name in sorted(incoming_set & expected_set):
        spec = expected_map[col_name]
        for row in sample_rows:
            val = row.get(col_name)
            if val is None or str(val).strip() == "":
                continue
            inferred = _infer_value_type(val)
            if not _is_compatible(inferred, spec.dtype):
                type_mismatches.append(
                    {
                        "column": col_name,
                        "expected": spec.dtype,
                        "observed": inferred,
                        "sample_value": str(val),
                    }
                )
                break

    has_breaking_drift = bool(missing_required or type_mismatches)
    has_any_drift = bool(added_columns or missing_columns or type_mismatches)

    return {
        "has_any_drift": has_any_drift,
        "has_breaking_drift": has_breaking_drift,
        "added_columns": added_columns,
        "missing_columns": missing_columns,
        "missing_required": missing_required,
        "type_mismatches": type_mismatches,
    }
