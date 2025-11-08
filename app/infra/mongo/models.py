from __future__ import annotations
from datetime import datetime
from typing import Any, Optional

from bson import ObjectId
from pydantic import BaseModel, Field, ConfigDict


class PyObjectId(ObjectId):
    @classmethod
    def __get_pydantic_core_schema__(cls, _source_type, _handler):
        from pydantic_core import core_schema
        return core_schema.no_info_after_validator_function(
            cls, core_schema.str_schema()
        )

    @classmethod
    def __call__(cls, value: Any) -> "PyObjectId":
        return ObjectId(str(value))


class MongoModel(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )
    id: Optional[PyObjectId] = Field(default=None, alias="_id")


class GpsEvent(MongoModel):
    driver_id: int
    order_id: Optional[int] = None
    loc: dict  # {"type": "Point", "coordinates": [lon, lat]}
    speed_kmh: Optional[float] = None
    battery_pct: Optional[float] = None
    src: Optional[str] = None
    ts: datetime


class OrderEvent(MongoModel):
    order_id: int
    prev_status: Optional[str] = None
    status: str
    payload: dict | None = None
    ts: datetime


class ModelRef(BaseModel):
    name: str = "xgb_eta"
    version: str
    hash: Optional[str] = None


class EtaPrediction(MongoModel):
    order_id: int
    driver_id: Optional[int] = None
    features: dict
    prediction_min: float
    prediction_ci: Optional[dict] = None
    model: ModelRef
    context: dict | None = None
    created_at: datetime
    final_real_min: Optional[float] = None
    absolute_error: Optional[float] = None


class ModelRegistry(MongoModel):
    name: str
    version: str
    path: str
    created_at: datetime
    metrics: dict
    training: dict | None = None
    status: str = "staging"  # active|staging|archived
    notes: Optional[str] = None
