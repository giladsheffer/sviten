from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from secrets import randbelow
from typing import Dict, List

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .room import RoomManager

app = FastAPI(title="Sviten Server", version="0.1.0")
rooms = RoomManager()
connections: Dict[str, List[WebSocket]] = defaultdict(list)
CLIENT_DIST = Path(__file__).resolve().parent.parent / "sviten_client_web" / "dist"
CLIENT_INDEX = CLIENT_DIST / "index.html"


class JoinTableRequest(BaseModel):
    player_id: str


class StartGameRequest(BaseModel):
    starting_stack: int = Field(default=200, ge=1)
    small_blind: int = Field(default=5, ge=1)
    big_blind: int = Field(default=10, ge=1)
    seed: int | None = None


class PlayerActionRequest(BaseModel):
    player_id: str
    action: str
    amount: int = 0
    discard_indices: list[int] | None = None


async def _broadcast_state() -> None:
    room = rooms.get_room()
    dead: List[WebSocket] = []
    for ws in connections.get("main", []):
        player_id = getattr(ws, "player_id", None)
        if not player_id:
            continue
        try:
            await ws.send_json({"type": "state_update", "table_id": "main", "state": room.player_view(player_id)})
        except Exception:
            dead.append(ws)
    if dead:
        connections["main"] = [ws for ws in connections["main"] if ws not in dead]


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/")
def web_client() -> FileResponse:
    if not CLIENT_INDEX.exists():
        raise HTTPException(status_code=404, detail="Web client build not found. Run: npm run build in sviten_client_web")
    return FileResponse(CLIENT_INDEX)


if CLIENT_DIST.exists():
    app.mount("/assets", StaticFiles(directory=CLIENT_DIST / "assets"), name="assets")


@app.post("/join")
def join_table(body: JoinTableRequest) -> dict:
    try:
        room = rooms.get_room()
        room.add_player(body.player_id)
        return {"table_id": "main", "players": room.players}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/start")
async def start_table(body: StartGameRequest) -> dict:
    try:
        room = rooms.get_room()
        seed = body.seed if body.seed is not None else randbelow(2_147_483_647) + 1
        room.start_hand(
            starting_stack=body.starting_stack,
            seed=seed,
            small_blind=body.small_blind,
            big_blind=body.big_blind,
        )
        await _broadcast_state()
        return {"table_id": "main", "seed": seed, "phase": room.ensure_game().phase}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/state")
def get_state(player_id: str) -> dict:
    try:
        room = rooms.get_room()
        if player_id not in room.players:
            raise HTTPException(status_code=403, detail="Player not seated at table")
        return {"table_id": "main", "state": room.player_view(player_id)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/action")
async def player_action(body: PlayerActionRequest) -> dict:
    try:
        room = rooms.get_room()
        if body.player_id not in room.players:
            raise HTTPException(status_code=403, detail="Player not seated at table")
        state = room.apply_player_action(
            player_id=body.player_id,
            action=body.action,
            amount=body.amount,
            discard_indices=body.discard_indices,
        )
        await _broadcast_state()
        return {"table_id": "main", "phase": state.phase, "current_turn": state.current_turn}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.websocket("/ws")
async def table_ws(websocket: WebSocket, player_id: str) -> None:
    await websocket.accept()
    try:
        room = rooms.get_room()
        if player_id not in room.players:
            await websocket.send_json({"type": "error", "message": "Player not seated at table"})
            await websocket.close(code=1008)
            return

    setattr(websocket, "player_id", player_id)
    connections["main"].append(websocket)

    try:
        await websocket.send_json({"type": "connected", "table_id": "main", "player_id": player_id})
        room = rooms.get_room()
        if room.game_state is not None:
            await websocket.send_json({"type": "state_update", "table_id": "main", "state": room.player_view(player_id)})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        connections["main"] = [ws for ws in connections["main"] if ws is not websocket]
