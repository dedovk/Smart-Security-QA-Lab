from typing import Annotated, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pymongo.errors import ConnectionFailure
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from contextlib import asynccontextmanager

from pymongo import MongoClient, ReturnDocument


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
        yield
    finally:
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
    result = app.state.devices.delete_one({"id": device_id})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Device not found")


@app.post("/devices/{device_id}/arm", response_model=DeviceResponse)
def arm_device(device_id: str):
    device = app.state.devices.find_one_and_update(
        {"id": device_id},
        {"$set": {"armed": True}},
        projection={"_id": 0},
        return_document=ReturnDocument.AFTER,
    )

    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    return device


@app.post("/devices/{device_id}/disarm", response_model=DeviceResponse)
def disarm_device(device_id: str):
    device = app.state.devices.find_one_and_update(
        {"id": device_id},
        {"$set": {"armed": False}},
        projection={"_id": 0},
        return_document=ReturnDocument.AFTER,
    )

    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    return device
