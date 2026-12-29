import re
from dataclasses import dataclass

from app.llm import stream_reply
from app.story import Choice, PathState, Scene, Story

ENTER = re.compile(r"\b(begin|start|enter|walk|continue|resume|take)\b.*\bpath\b", re.IGNORECASE)
LEAVE = re.compile(r"\b(leave|stop|quit|exit|end)\b.*\bpath\b", re.IGNORECASE)

CLASSIFIER = """
You label a phone caller's answer to a dilemma. Reply with exactly one option id, or none.
Reply none if the caller asks a question, argues, is undecided, seems in real distress
or talks about something else.
"""


@dataclass(frozen=True)
class Turn:
    note: str = ""
    narration: str = ""
    needs_reply: bool = True


def with_history(situation: str, state: PathState) -> str:
    if not state.decisions:
        return situation
    past = "; ".join(state.decisions.values())
    return (
        f"{situation}\nThe caller's past choices in trials: {past}. "
        "Refer to these when it sharpens your point."
    )


class Journey:
    def __init__(self, story: Story, state: PathState) -> None:
        self._story = story
        self._state = state
        self._active = False

    async def respond(self, text: str) -> Turn:
        if self._active and LEAVE.search(text):
            self._active = False
            return Turn(self._note("The caller is leaving the path. Dismiss them briefly."))

        scene = self._story.next_scene(self._state)
        if not self._active:
            if scene and ENTER.search(text):
                self._active = True
                return Turn(narration=scene.text, needs_reply=False)
            if not scene:
                return Turn(self._note("The caller has already completed all your trials."))
            return Turn(self._note("The caller can say 'begin the path' to face your dilemmas."))

        choice = await self._classify(scene, text)
        if not choice:
            return Turn(self._note(f"The caller has not yet decided this dilemma: {scene.text}"))

        self._story.choose(self._state, scene, choice)
        following = self._story.next_scene(self._state)
        note = self._note(
            f"The caller just chose to {choice.label}. Judge that choice in one or two "
            "sentences and name its price. Ask no question and describe no new events."
        )
        if following:
            return Turn(note, following.text)
        self._active = False
        return Turn(note, f"Your path is walked. I name you {self._story.title(self._state)}.")

    async def _classify(self, scene: Scene, text: str) -> Choice | None:
        options = "\n".join(f"{choice.id}: {choice.label}" for choice in scene.choices)
        question = f"Dilemma: {scene.text}\nOptions:\n{options}\nCaller said: {text}"
        history = [{"role": "user", "content": question}]
        answer = "".join([token async for token in stream_reply(CLASSIFIER, history)])
        label = answer.strip().strip(".\"'`").lower()
        return next((choice for choice in scene.choices if choice.id == label), None)

    def _note(self, situation: str) -> str:
        return with_history(situation, self._state)
