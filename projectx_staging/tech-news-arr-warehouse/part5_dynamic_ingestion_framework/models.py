"""Pydantic v2 declarative pipeline & data-contract configuration models."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

ColumnType = Literal["str", "int", "float", "bool"]


class ColumnSpec(BaseModel):
    name: str
    dtype: ColumnType
    nullable: bool = True
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    allowed_values: Optional[List[str]] = None


class PipelineConfig(BaseModel):
    pipeline_id: str
    source_path: str
    target_table: str
    primary_key: str
    load_mode: Literal["append", "upsert"] = "upsert"
    allow_schema_evolution: bool = False
    min_quality_score_pct: float = Field(default=95.0, ge=0.0, le=100.0)
    columns: List[ColumnSpec]


class FrameworkConfig(BaseModel):
    database_path: str = "data/warehouse.duckdb"
    quarantine_dir: str = "data/quarantine"
    pipelines: List[PipelineConfig]

    def get_pipeline(self, pipeline_id: str) -> PipelineConfig:
        for p in self.pipelines:
            if p.pipeline_id == pipeline_id:
                return p
        raise KeyError(f"Unknown pipeline_id: {pipeline_id}")
