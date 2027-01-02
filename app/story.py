from dataclasses import dataclass, field
from app.speech import interpret

from app.origins import Origin

GUIDE = ("Choose one or two. You can add why. Say repeat, restart story, "
         "or leave story to talk. Eight resumes a paused story.")


@dataclass
class Path:
    origin: Origin
    choices: list[int] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)

    @property
    def complete(self):
        return len(self.choices) == len(self.origin.memories)

    def scene(self):
        m = self.origin.memories[len(self.choices)]
        echo = self.origin.echoes[self.choices[0]] + " " if len(self.choices) == 2 else ""
        return f"{m.scene} {echo}One. {m.options[0]}. Two. {m.options[1]}."

    def choose(self, text):
        m = self.origin.memories[len(self.choices)]
        choice = interpret(text, m.options)
        if choice is None:
            return ("You can question the choice. In this memory, which gets closer? "
                    f"One, {m.options[0]}. Two, {m.options[1]}. Tell me why, or say leave story to discuss it.")
        self.choices.append(choice)
        self.reasons.append(text[:300])
        result = m.effects[choice]
        if not self.complete:
            return f"{result} {self.scene()}"
        different = [i for i, step in enumerate(self.origin.memories)
                     if self.choices[i] != step.lived]
        if different:
            i = different[0]
            step = self.origin.memories[i]
            comparison = (f"Here's where our paths first split. Your answer was, "
                          f"{step.options[self.choices[i]]}. Mine was, "
                          f"{step.options[step.lived]}.")
        else:
            comparison = "Three times you chose exactly as I did. Were your reasons the same?"
        return f"{result} {comparison} {self.origin.confession} {self.origin.question}"

    def matches(self):
        return self.complete and all(p == m.lived for m, p in zip(self.origin.memories, self.choices))

    def branch(self, changed=False):
        choices = self.choices.copy()
        if changed:
            choices[-1] ^= 1
        return choices

    def context(self, alternate=False, changed=False):
        lines = [self.origin.title]
        if not alternate:
            lines.append(self.origin.confession)
        for i, (step, pick, words) in enumerate(zip(self.origin.memories, self.choices, self.reasons)):
            lived = self.branch(changed)[i] if alternate else step.lived
            lines.append(f"{step.scene} Your own past: {step.options[lived]}. {step.effects[lived]} "
                         f"Caller in fiction: {step.options[pick]}. {step.effects[pick]} "
                         f"Caller utterance: {words!r}")
        return "\n".join(lines)
