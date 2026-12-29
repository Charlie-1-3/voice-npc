"""Stands in for Twilio. Start a line with ! to interrupt the reply."""
import asyncio
import json
import sys

from twilio.request_validator import RequestValidator
from websockets.asyncio.client import connect

from app.config import require_env


async def main() -> None:
    validator = RequestValidator(require_env("TWILIO_AUTH_TOKEN"))
    signature = validator.compute_signature(f"wss://{require_env('PUBLIC_HOST')}/ws", {})
    headers = {"X-Twilio-Signature": signature}

    async with connect("ws://127.0.0.1:8000/ws", additional_headers=headers, proxy=None) as socket:
        number = sys.argv[1] if len(sys.argv) > 1 else "+15550000001"
        setup = {"type": "setup", "callSid": "CA-local", "from": number}
        await socket.send(json.dumps(setup))
        while line := await asyncio.to_thread(input, "you> "):
            cut = line.startswith("!")
            prompt = {"type": "prompt", "voicePrompt": line.lstrip("!"), "last": True}
            await socket.send(json.dumps(prompt))
            heard = ""
            voice = ""
            while True:
                reply = json.loads(await socket.recv())
                heard += reply["token"]
                if reply["lang"] != voice:
                    voice = reply["lang"]
                    print(f"[{voice}] ", end="")
                print(reply["token"], end="", flush=True)
                if cut and not reply["last"]:
                    interrupt = {"type": "interrupt", "utteranceUntilInterrupt": heard}
                    await socket.send(json.dumps(interrupt))
                    await drain(socket)
                    break
                if reply["last"]:
                    break
            print()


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
