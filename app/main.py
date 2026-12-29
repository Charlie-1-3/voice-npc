import logging
import os
from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from twilio.request_validator import RequestValidator
from twilio.twiml.voice_response import Connect, VoiceResponse

from app.config import require_env
from app.conversation import Conversation
from app.memory import CallerStore
from app.roster import OPENING, WELCOME_BACK, Roster
from app.story import load_story

logger = logging.getLogger("uvicorn.error")
app = FastAPI(title="infinite-paradox")

roster = Roster(require_env("CHARACTERS").split(","))
for character in roster.characters:
    if character.story:
        load_story(character.story)  # fail at startup, not mid-call
public_host = os.getenv("RENDER_EXTERNAL_HOSTNAME") or require_env("PUBLIC_HOST")
validator = RequestValidator(require_env("TWILIO_AUTH_TOKEN"))
store = CallerStore()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
@app.api_route("/health/db", methods=["GET", "HEAD"])
async def database_health() -> dict[str, str]:
    if not await store.is_reachable():
        raise HTTPException(status_code=503)
    return {"status": "ok"}

@app.post("/voice")
async def voice(request: Request) -> Response:
    form = dict(await request.form())
    signature = request.headers.get("X-Twilio-Signature", "")
    if not validator.validate(f"https://{public_host}/voice", form, signature):
        raise HTTPException(status_code=403)

    memory = await store.open(form.get("From", ""))
    connect = Connect()
    relay_noun = connect.conversation_relay(
        url=f"wss://{public_host}/ws",
        welcome_greeting=WELCOME_BACK if memory.record else OPENING,
        hints=",".join(c.name for c in roster.characters),
    )
    for c in roster.characters:
        relay_noun.language(code=c.voice_language, voice=c.voice or None)
    twiml = VoiceResponse()
    twiml.append(connect)
    return Response(str(twiml), media_type="application/xml")


@app.websocket("/ws")
async def relay(socket: WebSocket) -> None:
    signature = socket.headers.get("X-Twilio-Signature", "")
    if not validator.validate(f"wss://{public_host}/ws", {}, signature):
        await socket.close(code=1008)
        return

    await socket.accept()
    conversation: Conversation | None = None
    try:
        while True:
            message = await socket.receive_json()
            match message["type"]:
                case "setup":
                    logger.info("Call started: %s", message["callSid"])
                    memory = await store.open(message.get("from", ""))
                    conversation = Conversation(roster, socket.send_json, memory)
                case "prompt" if message["last"] and conversation:
                    await conversation.hear(message["voicePrompt"])
                case "interrupt" if conversation:
                    await conversation.interrupt(message["utteranceUntilInterrupt"])
                case "error":
                    logger.error("Conversation Relay: %s", message["description"])
    except WebSocketDisconnect:
        logger.info("Call ended")
    finally:
        if conversation:
            await conversation.close()