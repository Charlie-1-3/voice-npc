import asyncio
import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import asdict

from app.arena import Arena
from app.character import Character
from app.journey import Journey, Turn, with_history
from app.llm import LLMError, stream_reply
from app.memory import CallerMemory
from app.roster import Roster
from app.story import PathState, load_story

MAX_HISTORY = 12
FALLBACK = "My thoughts were disturbed. Say that again."
FORGET = re.compile(r"(please )?(forget me|(erase|delete) my (memory|data))( please)?")
FORGOTTEN = "It is done. I will not remember this call or the ones before it."
NOT_FORGOTTEN = "I could not erase your record just now. Please ask again later."

logger = logging.getLogger("uvicorn.error")
Send = Callable[[dict], Awaitable[None]]


class Conversation:
    """One call: routes speech to the active character and keeps each one's history apart."""

    def __init__(self, roster: Roster, send: Send, memory: CallerMemory) -> None:
        self._roster = roster
        self._send = send
        self._memory = memory
        record = memory.record or {}
        state = PathState(**record.get("state", {}))
        self._state = state
        self._journeys = self._new_journeys()
        self._histories: dict[str, list[dict[str, str]]] = {c.id: [] for c in roster.characters}
        for character_id, history in record.get("histories", {}).items():
            if character_id in self._histories:
                self._histories[character_id] = history
        self._met: set[str] = set(record.get("met", []))
        self._current = roster.characters[0]
        self._chosen = False
        self._arena = Arena(roster, self._say_as)
        self._in_debate = False
        self._reply: asyncio.Task[None] | None = None

    def _new_journeys(self) -> dict[str, Journey]:
        return {
            c.id: Journey(load_story(c.story), self._state)
            for c in self._roster.characters
            if c.story
        }

    @property
    def _history(self) -> list[dict[str, str]]:
        return self._histories[self._current.id]

    async def hear(self, text: str) -> None:
        await self.stop()
        target = self._roster.requested(text)
        arena = self._arena
        self._in_debate = False
        if FORGET.fullmatch(text.lower().strip(" .!?")):
            arena.close()
            self._reply = asyncio.create_task(self._forget())
        elif arena.active and (side := arena.side_taken(text)):
            self._current = arena.challenger(side)
            self._chosen = True
            self._met.add(self._current.id)
            self._history.append({"role": "user", "content": text})
            self._reply = asyncio.create_task(self._judge(text, side))
        elif target and not arena.opens(text) and (
            arena.active or target != self._current or not self._chosen
        ):
            arena.close()
            self._reply = asyncio.create_task(self._switch(target))
        elif arena.active or arena.opens(text):
            self._in_debate = True
            self._reply = asyncio.create_task(self._debate(text))
        else:
            self._chosen = True
            self._met.add(self._current.id)
            self._history.append({"role": "user", "content": text})
            self._reply = asyncio.create_task(self._speak(text))
        self._reply.add_done_callback(_log_failure)

    async def interrupt(self, heard: str) -> None:
        """Keep only what the caller actually heard of the last reply."""
        await self.stop()
        if self._in_debate:
            self._arena.interrupt(heard)
            return
        if not self._history:
            return
        if self._history[-1]["role"] == "assistant":
            self._history.pop()
        if heard:
            self._history.append({"role": "assistant", "content": heard})

    async def close(self) -> None:
        await self.stop()
        if self._met or self._state.decisions:
            await self._memory.save(self._record())

    def _record(self) -> dict:
        histories = {key: value[-MAX_HISTORY:] for key, value in self._histories.items()}
        return {"state": asdict(self._state), "histories": histories, "met": sorted(self._met)}

    async def stop(self) -> None:
        if self._reply:
            self._reply.cancel()
            await asyncio.wait([self._reply])
            self._reply = None

    def _recent_history(self) -> list[dict[str, str]]:
        recent = self._history[-MAX_HISTORY:]
        while recent and recent[0]["role"] != "user":
            recent = recent[1:]
        return recent

    async def _switch(self, target: Character) -> None:
        line = target.welcome_back if target.id in self._met else target.greeting
        self._current = target
        self._chosen = True
        self._met.add(target.id)
        self._history.append({"role": "assistant", "content": line})
        await self._say(line, last=True)

    async def _debate(self, text: str) -> None:
        try:
            await self._arena.handle(text)
        except LLMError as error:
            logger.error("%s", error)
            await self._say(FALLBACK, last=True)

    async def _judge(self, text: str, side: Character) -> None:
        try:
            line = await self._arena.verdict(text, side, self._state)
        except LLMError as error:
            logger.error("%s", error)
            await self._say(FALLBACK, last=True)
            return
        self._history.append({"role": "assistant", "content": line})

    async def _forget(self) -> None:
        erased = await self._memory.forget()
        if erased:
            self._met.clear()
            self._state = PathState()
            self._journeys = self._new_journeys()
            for history in self._histories.values():
                history.clear()
        await self._say(FORGOTTEN if erased else NOT_FORGOTTEN, last=True)

    async def _plan(self, text: str) -> Turn:
        journey = self._journeys.get(self._current.id)
        if journey:
            return await journey.respond(text)
        return Turn(with_history("", self._state))

    async def _speak(self, text: str) -> None:
        spoken = ""
        turn = Turn()
        try:
            turn = await self._plan(text)
            if turn.needs_reply:
                instructions = (
                    f"{self._current.system_prompt()}\n\n"
                    f"You first greeted this caller with: {self._current.greeting}\n{turn.note}"
                )
                async for token in stream_reply(instructions, self._recent_history()):
                    spoken += token
                    await self._say(token)
        except LLMError as error:
            logger.error("%s", error)
            if not turn.narration:
                await self._say(FALLBACK)
        if turn.narration:
            narration = f" {turn.narration}"
            spoken += narration
            await self._say(narration)
        await self._say("", last=True)
        if spoken:
            self._history.append({"role": "assistant", "content": spoken.strip()})

    async def _say(self, token: str, last: bool = False) -> None:
        await self._say_as(token, self._current, last)

    async def _say_as(self, token: str, speaker: Character, last: bool) -> None:
        message = {"type": "text", "token": token, "last": last}
        await self._send({**message, "lang": speaker.voice_language})


def _log_failure(task: asyncio.Task[None]) -> None:
    if not task.cancelled() and task.exception():
        logger.error("Reply failed", exc_info=task.exception())