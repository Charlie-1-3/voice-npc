"""Process-local counters. Do not retain speech, phone numbers or call identifiers."""
from collections import Counter, defaultdict, deque
from time import monotonic

counts = Counter()
samples = defaultdict(lambda: deque(maxlen=256))


def elapsed(name, start):
    samples[name].append(round((monotonic() - start) * 1000))


def summary():
    result = {}
    for key, values in samples.items():
        ordered = sorted(values)
        if ordered:
            result[key] = {f"p{p}": ordered[(len(ordered)*p - 1)//100] for p in (50, 95)}
            result[key]["n"] = len(ordered)
    return {"counts": dict(counts), "milliseconds": result}


class CallTiming:
    def __init__(self):
        self.end = self.prompt = None

    def event(self, msg):
        name = msg.get("name")
        value = msg.get("value")
        if name == "clientSpeaking":
            if value is False or str(value).lower() in ("false", "end", "stopped", "stop"):
                self.end = monotonic()
            else:
                self.end = self.prompt = None
        if name == "agentSpeaking" and (value is True or str(value).lower() in
                                        ("true", "start", "started")):
            if self.prompt is not None:
                elapsed("prompt_to_relay_speech", self.prompt)
                if self.end is not None and self.end <= self.prompt:
                    elapsed("relay_turn_gap", self.end)
            self.end = self.prompt = None
