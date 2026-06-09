import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.state import get_state

router = APIRouter()


@router.websocket("/ws/sim")
async def sim_ws(websocket: WebSocket) -> None:
    await websocket.accept()
    state = get_state()
    last_index = 0
    try:
        while True:
            new_index, events = state.pop_events(last_index)
            last_index = new_index
            for event in events:
                await websocket.send_json(event.model_dump())
            execution = state.execution_state()
            world = state.world.get_world_state(execution).model_dump()
            await websocket.send_json({"type": "world_update", "world": world})
            await asyncio.sleep(0.05 if execution.active else 0.25)
    except WebSocketDisconnect:
        return
