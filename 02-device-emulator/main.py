from time import sleep
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool


class DeviceRegistration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["motion", "door", "smoke"]
    battery: Annotated[int, Field(strict=True, ge=0, le=100)]


class Device(DeviceRegistration):
    id: str
    armed: bool = False
    online: bool = True


class AvailabilityUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    online: StrictBool


class LatencyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delay_seconds: Annotated[float, Field(ge=0, le=10)]


app = FastAPI(
    title="Smart Security Device Emulator",
    description="An in-memory HTTP emulator for smart security devices.",
    version="1.0.0",
)

# In-memory storage keeps this first version easy to run and inspect.
devices: dict[str, Device] = {}
device_delays: dict[str, float] = {}


def get_online_device(device_id: str) -> Device:
    device = devices.get(device_id)

    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    if not device.online:
        raise HTTPException(status_code=503, detail="Device is offline")

    sleep(device_delays.get(device_id, 0))
    return device


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.put("/devices/{device_id}", response_model=Device)
def register_device(device_id: str, payload: DeviceRegistration) -> Device:
    current = devices.get(device_id)

    if current is None:
        current = Device(id=device_id, **payload.model_dump())
    else:
        current = current.model_copy(update=payload.model_dump())

    devices[device_id] = current
    return current


@app.get("/devices/{device_id}", response_model=Device)
def read_device(device_id: str) -> Device:
    return get_online_device(device_id)


@app.post("/devices/{device_id}/arm", response_model=Device)
def arm_device(device_id: str) -> Device:
    device = get_online_device(device_id)
    updated = device.model_copy(update={"armed": True})
    devices[device_id] = updated
    return updated


@app.post("/devices/{device_id}/disarm", response_model=Device)
def disarm_device(device_id: str) -> Device:
    device = get_online_device(device_id)
    updated = device.model_copy(update={"armed": False})
    devices[device_id] = updated
    return updated


@app.patch("/_test/devices/{device_id}/availability", response_model=Device)
def set_device_availability(
    device_id: str,
    payload: AvailabilityUpdate,
) -> Device:
    device = devices.get(device_id)

    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    updated = device.model_copy(update={"online": payload.online})
    devices[device_id] = updated
    return updated


@app.patch("/_test/devices/{device_id}/latency")
def set_device_latency(
    device_id: str,
    payload: LatencyUpdate,
) -> dict[str, str | float]:
    if device_id not in devices:
        raise HTTPException(status_code=404, detail="Device not found")

    device_delays[device_id] = payload.delay_seconds
    return {"id": device_id, "delay_seconds": payload.delay_seconds}


@app.delete("/devices/{device_id}", status_code=204)
def delete_device(device_id: str) -> Response:
    if device_id not in devices:
        raise HTTPException(status_code=404, detail="Device not found")

    del devices[device_id]
    device_delays.pop(device_id, None)
    return Response(status_code=204)
