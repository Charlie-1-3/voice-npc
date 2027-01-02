from dataclasses import dataclass, field
import re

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
        value = text.lower().strip(" .!?")
        match = re.match(r"^(?:(?:i choose|i pick|option|choice|number) )?(one|two|first|second|1|2)\b", value)
        if match:
            choice = int(match[1] in ("two", "second", "2"))
        else:
            choice = next((i for i, opt in enumerate(m.options) if value == opt.lower()), None)
        if choice is None:
            return "I missed your choice. Say one or two, or say repeat."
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

    def context(self):
        lines = [self.origin.title, self.origin.confession]
        for step, pick, words in zip(self.origin.memories, self.choices, self.reasons):
            lines.append(f"{step.scene} Your own past: {step.options[step.lived]}. "
                         f"Caller in fiction: {step.options[pick]}. {step.effects[pick]} "
                         f"Caller utterance: {words!r}")
        return "\n".join(lines)
