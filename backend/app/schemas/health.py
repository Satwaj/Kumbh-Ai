from typing import Literal

from pydantic import BaseModel

ServiceState = Literal["ok", "unavailable"]


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    api: ServiceState
    database: ServiceState
    # Model name -> state. Empty until the first model is trained in Phase 4.
    models: dict[str, ServiceState]
