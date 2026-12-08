from datetime import datetime

from pydantic import BaseModel


class TelemeterRespond(BaseModel):
    temperature_reading: float
    humidity_reading: float
    created_at: datetime


class AnalizeRespons(BaseModel):
    percentage: float
