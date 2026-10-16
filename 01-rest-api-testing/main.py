from typing import Annotated, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

app = FastAPI(
    title="Smart Security QA Lab",
    description="This is a REST API for testing purposes.",
    version="1.0.0",
)


class HealthResponse(BaseModel):
    status: Literal["ok"]


class DeviceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[
        str,
        StringConstraints(
            strict=True,
            strip_whitespace=True,
            min_length=3,
            max_length=30,
        ),
    ]
    type: Literal["motion", "door", "smoke"]
    battery: Annotated[int, Field(strict=True, ge=0, le=100)]


class DeviceResponse(DeviceCreate):
    id: str
    armed: bool


devices: dict[str, DeviceResponse] = {}


@app.get("/health", response_model=HealthResponse)
def health():
    return {"status": "ok"}


@app.post("/devices", status_code=201, response_model=DeviceResponse)
def create_device(payload: DeviceCreate):
    device = DeviceResponse(
        **payload.model_dump(),
        id=str(uuid4()),
        armed=False,
    )
    devices[device.id] = device
    return device


@app.get("/devices", response_model=list[DeviceResponse])
def list_devices():
    return list(devices.values())


@app.get("/devices/{device_id}", response_model=DeviceResponse)
def get_device(device_id: str):
    if device_id not in devices:
        raise HTTPException(status_code=404, detail="Device not found")

    return devices[device_id]


@app.delete("/devices/{device_id}", status_code=204)
def delete_device(device_id: str):
    if device_id not in devices:
        raise HTTPException(status_code=404, detail="Device not found")

    del devices[device_id]


@app.post("/devices/{device_id}/arm", response_model=DeviceResponse)
def arm_device(device_id: str):
    if device_id not in devices:
        raise HTTPException(status_code=404, detail="Device not found")

    device = devices[device_id]
    device.armed = True
    return device


@app.post("/devices/{device_id}/disarm", response_model=DeviceResponse)
def disarm_device(device_id: str):
    if device_id not in devices:
        raise HTTPException(status_code=404, detail="Device not found")

    device = devices[device_id]
    device.armed = False
    return device
