from typing import Annotated, Literal
from uuid import uuid4
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
import httpx
from pymongo.errors import ConnectionFailure
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from pymongo import MongoClient


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = MongoClient(
        "mongodb://127.0.0.1:27017",
        serverSelectionTimeoutMS=3000,
    )

    try:
        client.admin.command("ping")

        collection = client["smart_security"]["devices"]
        collection.create_index("id", unique=True)

        app.state.devices = collection
        app.state.device_client = httpx.Client(
            base_url=os.getenv(
                "DEVICE_EMULATOR_URL",
                "http://127.0.0.1:8001",
            ),
            timeout=httpx.Timeout(2.0),
        )
        yield
    finally:
        if hasattr(app.state, "device_client"):
            app.state.device_client.close()
        client.close()


app = FastAPI(
    title="Smart Security QA Lab",
    description="This is a REST API for testing purposes.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(ConnectionFailure)
async def database_connection_error(
    request: Request,
    exc: ConnectionFailure,
):
    return JSONResponse(
        status_code=503,
        content={"detail": "Database temporarily unavailable"},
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


def request_emulator(
    method: str,
    path: str,
    *,
    json: dict | None = None,
) -> httpx.Response:
    try:
        return app.state.device_client.request(method, path, json=json)
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail="Device service temporarily unavailable",
        ) from exc


def require_emulator_success(response: httpx.Response) -> None:
    if response.is_success:
        return

    if response.status_code >= 500:
        raise HTTPException(
            status_code=503,
            detail="Device service temporarily unavailable",
        )

    raise HTTPException(
        status_code=502,
        detail="Device service rejected the request",
    )


def send_device_command(device: dict, command: Literal["arm", "disarm"]) -> dict:
    path = f"/devices/{device['id']}/{command}"
    response = request_emulator("POST", path)

    if response.status_code == 404:
        # The emulator keeps state in memory. Re-register after it restarts.
        registration = request_emulator(
            "PUT",
            f"/devices/{device['id']}",
            json={"type": device["type"], "battery": device["battery"]},
        )
        require_emulator_success(registration)
        response = request_emulator("POST", path)

    require_emulator_success(response)
    return response.json()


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

    app.state.devices.insert_one(device.model_dump())

    try:
        response = request_emulator(
            "PUT",
            f"/devices/{device.id}",
            json={"type": device.type, "battery": device.battery},
        )
        require_emulator_success(response)
    except HTTPException:
        app.state.devices.delete_one({"id": device.id})
        raise

    return device


@app.get("/devices", response_model=list[DeviceResponse])
def list_devices():
    return list(app.state.devices.find({}, {"_id": 0}))


@app.get("/devices/{device_id}", response_model=DeviceResponse)
def get_device(device_id: str):
    device = app.state.devices.find_one(
        {"id": device_id},
        {"_id": 0},
    )

    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    return device


@app.delete("/devices/{device_id}", status_code=204)
def delete_device(device_id: str):
    device = app.state.devices.find_one({"id": device_id}, {"_id": 0})

    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    response = request_emulator("DELETE", f"/devices/{device_id}")

    if response.status_code != 404:
        require_emulator_success(response)

    app.state.devices.delete_one({"id": device_id})


@app.post("/devices/{device_id}/arm", response_model=DeviceResponse)
def arm_device(device_id: str):
    device = app.state.devices.find_one({"id": device_id}, {"_id": 0})

    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    emulator_device = send_device_command(device, "arm")
    app.state.devices.update_one(
        {"id": device_id},
        {"$set": {"armed": emulator_device["armed"]}},
    )
    device["armed"] = emulator_device["armed"]
    return device


@app.post("/devices/{device_id}/disarm", response_model=DeviceResponse)
def disarm_device(device_id: str):
    device = app.state.devices.find_one({"id": device_id}, {"_id": 0})

    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    emulator_device = send_device_command(device, "disarm")
    app.state.devices.update_one(
        {"id": device_id},
        {"$set": {"armed": emulator_device["armed"]}},
    )
    device["armed"] = emulator_device["armed"]
    return device
