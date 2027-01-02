"""Run with python -m scripts.check_voices. Sends seven fictional prompts."""
import asyncio
from time import monotonic

from app.conversation import Conversation
from app.memory import CallerMemory
from app.monitor import counts, summary
from app.roster import VOICES, VOICE_KEYS
from scripts.fake_call import LocalStore


async def check():
    async def send(msg):
        print(msg["token"], end="", flush=True)

    for i, voice in enumerate(VOICES):
        call = Conversation(send, CallerMemory(LocalStore(), "probe", None))
        call.index = i
        print(f"\n{voice.name} [{VOICE_KEYS[i]}]")
        await call.key("8")
        for digit in "111":
            await call.key(digit)
        await call.hear("alternate")
        print("\nLive response:")
        start = monotonic()
        await call.hear("What was your first decision, and who paid for it?")
        await call.reply
        print(f" ({monotonic()-start:.2f}s)")
        await call.close()
    print(summary())
    if counts["fallbacks"]:
        raise SystemExit("Some requests fell back. Check model access and latency.")


if __name__ == "__main__":
    asyncio.run(check())
