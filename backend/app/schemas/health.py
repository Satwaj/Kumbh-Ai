from typing import Literal

from pydantic import BaseModel

ServiceState = Literal["ok", "unavailable"]


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    api: ServiceState
    database: ServiceState
    models: dict[str, ServiceState]
