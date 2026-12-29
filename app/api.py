import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
import requests

from app.config import settings
from app.main import run_cycle, seed_historical_data
from app.storage import PostgresStorage
from app.metrics import WS_ACTIVE_CLIENTS

class ConnectionManager:
    def __init__(self) -> None:
        self.clients: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.clients.append(ws)
        WS_ACTIVE_CLIENTS.set(len(self.clients))

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self.clients:
            self.clients.remove(ws)
            WS_ACTIVE_CLIENTS.set(len(self.clients))

    async def broadcast(self, data: dict[str, Any]) -> None:
        for ws in list(self.clients):
            try:
                await ws.send_json(data)
            except Exception:
                self.disconnect(ws)


manager = ConnectionManager()
repo = PostgresStorage(settings.database_url)
latest_snapshot: dict[str, Any] = {}


async def collector_loop() -> None:
    global latest_snapshot
    with requests.Session() as session:
        await asyncio.to_thread(seed_historical_data, repo, settings, session)
        while True:
            latest_snapshot = await asyncio.to_thread(run_cycle, repo, settings, session)
            await manager.broadcast(latest_snapshot)
            await asyncio.sleep(settings.poll_interval_seconds)


@asynccontextmanager
async def lifespan(FastAPI) -> AsyncIterator[None]:
    repo.init_db()
    task = asyncio.create_task(collector_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="Crypto Tracker API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/healthz")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/snapshot")
def get_snapshot() -> dict[str, Any]:
    return latest_snapshot


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    await manager.connect(ws)
    try:
        if latest_snapshot:
            await ws.send_json(latest_snapshot)
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)
