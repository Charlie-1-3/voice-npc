"""Loopback-only browser demo. No database or telephony credentials required."""
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

from app.conversation import Conversation
from app.memory import CallerMemory
from app.origins import ORIGINS
from app.roster import OPENING, VOICES
from scripts.fake_call import LocalStore

app = FastAPI()


@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("studio.html"))


@app.websocket("/call")
async def connect(ws: WebSocket):
    if ws.headers.get("origin") not in ("http://127.0.0.1:8000", "http://localhost:8000"):
        await ws.close(code=1008)
        return
    await ws.accept()
    store = LocalStore()
    generation = 0

    async def send(message):
        path = call.paths.get(call.index)
        options = []
        if call.in_story:
            options = path.origin.memories[len(path.choices)].options
        await ws.send_json(dict(message, speaker=call.label, options=options,
                                generation=generation, gathering=bool(call.gathering),
                                complete=bool(path and path.complete), alternate=call.alternate))

    call = Conversation(send, CallerMemory(store, "local", None))
    await ws.send_json({"roster": [[v.name, ORIGINS[v.name].title] for v in VOICES]})
    await call.say(OPENING)
    try:
        while True:
            text = (await ws.receive_text()).strip()[:1500]
            if not text:
                continue
            await call.stop()
            generation += 1
            if text == "/call":
                await call.close()
                call = Conversation(send, CallerMemory(store, "local", store.record))
                await call.say(OPENING)
            elif text == "/interrupt":
                await call.interrupt("")
            elif len(text) == 1 and text in "0123456789*#":
                await call.key(text)
            else:
                await call.hear(text)
    except WebSocketDisconnect:
        pass
    finally:
        await call.close()
