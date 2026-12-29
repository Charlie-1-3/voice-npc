"""Stands in for Twilio. Start a line with ! to interrupt the reply."""
import asyncio
import json
import os
import sys

from twilio.request_validator import RequestValidator
from websockets.asyncio.client import connect

from app.config import require_env

QUIET_SECONDS = 4


async def main() -> None:
    validator = RequestValidator(require_env("TWILIO_AUTH_TOKEN"))
    signature = validator.compute_signature(f"wss://{require_env('PUBLIC_HOST')}/ws", {})
    headers = {"X-Twilio-Signature": signature}
    number = sys.argv[1] if len(sys.argv) > 1 else "+15550000001"

    url = os.getenv("RELAY_URL", "ws://127.0.0.1:8000/ws")

    async with connect(url, additional_headers=headers, proxy=None) as socket:
        setup = {"type": "setup", "callSid": "CA-local", "from": number}
        await socket.send(json.dumps(setup))
        while line := await asyncio.to_thread(input, "you> "):
            prompt = {"type": "prompt", "voicePrompt": line.lstrip("!"), "last": True}
            await socket.send(json.dumps(prompt))
            await listen(socket, cut=line.startswith("!"))


async def listen(socket, cut: bool) -> None:
    """Prints every turn of the reply until the server has been quiet for a while."""
    heard, voice, turn_ended = "", "", False
    while True:
        try:
            timeout = QUIET_SECONDS if turn_ended else 30
            reply = json.loads(await asyncio.wait_for(socket.recv(), timeout))
        except TimeoutError:
            return
        if reply["token"] and reply["lang"] != voice:
            voice = reply["lang"]
            print(f"[{voice}] ", end="")
        heard += reply["token"]
        print(reply["token"], end="", flush=True)
        turn_ended = reply["last"]
        if turn_ended:
            print()
            heard, voice = "", ""
        if cut and reply["token"]:
            interrupt = {"type": "interrupt", "utteranceUntilInterrupt": heard or reply["token"]}
            await socket.send(json.dumps(interrupt))
            await drain(socket)
            print()
            return


async def drain(socket) -> None:
    try:
        while True:
            await asyncio.wait_for(socket.recv(), timeout=0.5)
    except TimeoutError:
        return


try:
    asyncio.run(main())
except (EOFError, KeyboardInterrupt):
    pass
