from pydantic import BaseModel


class TelemetryPayload(BaseModel):
    token: str
    temperature: float
    humidity: float
