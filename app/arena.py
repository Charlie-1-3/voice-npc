import re
from collections.abc import Awaitable, Callable

from app.character import Character
from app.llm import stream_reply
from app.roster import Roster
from app.story import PathState

OPEN = re.compile(
    r"^(?:please )?debate\b|\b(?:them|veyr and aruvan|aruvan and veyr) (?:to )?debate\b"
    r"|\b(?:enter|open|go to|take me to) (?:the )?(?:philosophical )?arena\b",
    re.IGNORECASE,
)
LEAVE = re.compile(r"\b(leave|stop|end|exit|close)\b.*\b(arena|debate)\b", re.IGNORECASE)
NEGATION = re.compile(r"\b(not|never|neither)\b|n't\b", re.IGNORECASE)

SCREEN = """
Decide if a phone caller's words are suitable for a staged philosophical debate between
fictional characters. Reply with exactly ok or no. Reply no if they suggest the caller or
someone else may be in danger or real distress, involve self-harm, seek help to hurt
someone, or target a real person or group.
"""
ASK_TOPIC = "The arena is open. What question shall we fight over?"
DECLINE = (
    "That should not be a contest. If you or someone else may be in danger, please contact "
    "emergency services or someone you trust now. I am here if you want to talk."
)
CLOSED = "The arena is closed."
INVITE = "Whose side are you on? Or challenge us."

Say = Callable[[str, Character, bool], Awaitable[None]]


class Arena:
    """A debate between the first two characters, judged by the caller."""

    def __init__(self, roster: Roster, say: Say) -> None:
        self._debaters = roster.characters[:2]
        self._say = say
        self._turns: list[list[str]] = []
        self._topic = ""
        self.active = False

    def opens(self, text: str) -> bool:
        return bool(OPEN.search(text))

    def side_taken(self, text: str) -> Character | None:
        if not self._turns or NEGATION.search(text):
            return None
        for character in self._debaters:
            names = "|".join(map(re.escape, character.aliases))
            pattern = (
                rf"\b(?:side with|agree with|vote for|choose|pick) (?:the )?(?:{names})\b"
                rf"|\b(?:{names}) (?:is right|wins|won)\b"
            )
            if re.search(pattern, text, re.IGNORECASE):
                return character
        return None

    def close(self) -> None:
        self.active = False
        self._topic = ""
        self._turns = []

    def interrupt(self, heard: str) -> None:
        for index, turn in enumerate(self._turns):
            if heard and heard.strip() in turn[1]:
                turn[1] = heard
                del self._turns[index + 1 :]
                return

    def challenger(self, side: Character) -> Character:
        return next(c for c in self._debaters if c != side)

    async def handle(self, text: str) -> None:
        """Opens a debate, or adds the caller's argument to the one in progress."""
        host = self._debaters[0]
        if LEAVE.search(text):
            self.close()
            await self._say(CLOSED, host, True)
            return

        if not self.active:
            self.close()
            self.active = True
            match = OPEN.search(text)
            text = re.sub(r"^\W*(?:about|on)?\b", "", text[match.end() :]).strip(" .?!")
            if not text:
                await self._say(ASK_TOPIC, host, True)
                return

        if not await self._is_suitable(text):
            self.close()
            await self._say(DECLINE, host, True)
            return

        if self._topic:
            self._turns.append(["Caller", text])
            await self._round()
        else:
            self._topic = text
            await self._round()
            await self._round()
        await self._say(INVITE, host, True)

    async def verdict(self, text: str, side: Character, state: PathState) -> str:
        """Records the caller's side and returns the other debater's challenge."""
        self.active = False
        challenger = self.challenger(side)
        if not await self._is_suitable(text):
            await self._say(DECLINE, challenger, True)
            return DECLINE
        state.decisions[f"arena_{len(state.decisions)}"] = (
            f"sided with {side.name} on the question: {self._topic}"
        )
        return await self._turn(
            challenger,
            f"The caller sided with {side.name} against you. Without sulking, put one hard "
            "question to the caller that tests that choice. Under 40 words.",
        )

    async def _round(self) -> None:
        first, second = self._debaters
        for speaker, opponent in ((first, second), (second, first)):
            await self._turn(
                speaker,
                f"You are in an arena debating {opponent.name} before the caller. Answer the "
                f"latest argument, name {opponent.name}'s or the caller's weakest point and "
                "give your own view. Under 40 words. Do not ask the caller anything.",
            )

    async def _turn(self, speaker: Character, task: str) -> str:
        said = "\n".join(f"{name}: {line}" for name, line in self._turns)
        history = [{"role": "user", "content": f"Question: {self._topic}\n{said}"}]
        turn = [speaker.name, ""]
        self._turns.append(turn)
        async for token in stream_reply(f"{speaker.system_prompt()}\n\n{task}", history):
            turn[1] += token
            await self._say(token, speaker, False)
        await self._say("", speaker, True)
        return turn[1]

    async def _is_suitable(self, text: str) -> bool:
        history = [{"role": "user", "content": text}]
        answer = "".join([token async for token in stream_reply(SCREEN, history)])
        return answer.strip().strip(".").lower() == "ok"