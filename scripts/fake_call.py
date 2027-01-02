import asyncio

from app.conversation import Conversation
from app.memory import CallerMemory
from app.roster import OPENING


class LocalStore:
    record = None

    async def put(self, caller_id, record):
        self.record = record

    async def delete(self, caller_id):
        self.record = None


async def send(message):
    print(message["token"], end="\n" if message["last"] else "", flush=True)


async def main():
    store = LocalStore()
    print("Stories offline, chat via configured model, local memory. /call to redial, /exit to quit.")
    while True:
        call = Conversation(send, CallerMemory(store, "local", store.record))
        print(OPENING)
        while True:
            text = input("> ").strip()
            if text in ("/call", "/exit"):
                await call.close()
                break
            if len(text) == 1 and text in "0123456789*#":
                await call.key(text)
            else:
                await call.hear(text)
            if call.reply:
                await call.reply
        if text == "/exit":
            return


if __name__ == "__main__":
    asyncio.run(main())
