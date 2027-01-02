"""Local speech repairs, story choices and small relationship state."""
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
import re

from app.roster import VOICES

ALIASES = {"donkeeper": 6, "donweaver": 2, "starbaker": 0, "oldkeeper": 1,
           "oakkeeper": 1, "amberheart": 4, "truthsear": 5, "stormgarden": 3}


def target(cmd):
    raw = re.sub("[^a-z]", "", cmd)
    name = re.sub(r"^(?:please)?(?:canitalkto|talkto|speakto|storyof|switchto)", "", raw)
    story = raw.startswith("storyof") or name.endswith("story")
    name = re.sub("s?story$", "", name)
    if name in ALIASES:
        return ALIASES[name], story, False
    for i, voice in enumerate(VOICES):
        if name == voice.name.lower():
            return i, story, False
    if len(name) < 6:
        return None
    score, i = max((SequenceMatcher(None, name, v.name.lower()).ratio(), i)
                   for i, v in enumerate(VOICES))
    score, i = max((score, i), max((SequenceMatcher(None, name, alias).ratio(), index)
                                  for alias, index in ALIASES.items()))
    if score >= .78:
        return i, story, True


# Extra phrases for decisions callers often express without the option's words.
CUES = {
    "Correct him in front of everyone": "lie|liar|expose|truth",
    "Let him take the praise": "silent|quiet|credit|applause",
    "Draw the descent": "map|safer|climbers", "Light the beacon": "signal|proof",
    "Row every night yourself": "myself|personally",
    "Test it in secret": "private|secretly|wait", "Try it in one classroom": "class|school|children",
    "Wait for her first sales": "earn|glazier", "Take the laboratory": "lab|sign|guild",
    "Open a workshop with the child": "kid|share", "Sail with one lifeboat": "now|immediately",
    "Accept his terms": "merchant|deal", "Pool the fishers' wages": "families|everyone",
    "Launch it alongside the old boat": "together|backup", "Wait for calm water trials": "safer|delay",
    "Cover for him": "lie|alibi", "Tell the kitchen the truth": "honest|honesty",
    "Serve the stranger": "hungry|visitor", "Give him your shifts": "rent|mine",
    "Let the ban stand": "banned|exclude", "Let the race stand": "ignore|sister",
    "Keep the result": "uphold|winner", "Restart with a flag": "rerun|again",
    "Publish both records": "disclose|release", "Take the seat and change future rules": "board|reform",
    "Ask your friend to teach you": "help|learn",
    "Spend your savings to keep the stall": "renew|pay", "Invite him to paint at home instead": "inside|privately",
    "Join the team": "royal|salary", "Go north alone": "solo|unmapped",
    "Give him your word": "promise|agree", "Tell him you plan to leave": "school|study",
    "Go to the concert": "daughter|solo|performance|recital|concert",
    "Row the worker home": "mill|ferry|crossing|worker",
    "Hand over the boat": "boatman|delegate|sell",
    "Publish tonight": "share|public", "Delay the ship": "repair|fix",
    "Serve the boy": "son|kid", "Call the foul": "disqualify",
    "Practise alone before dawn": "practice|myself", "Let the stall go": "quit|close",
    "Paint beside him in public": "festival|crowd",
}
STOP = set("the and him her with your for let one two take home first give you it in to of a at an on his instead".split())


def interpret(text, options):
    value = text.lower().strip(" .?!,")
    match = re.match(r"^(?:(?:i choose|i pick|option|choice|number|i'll go with) )?"
                     r"(one|two|first|second|1|2|won|to|too)\b", value)
    if match and (match[1] not in ("to", "too", "won") or value == match[1]):
        return int(match[1] in ("two", "second", "2", "to", "too"))
    if value in [o.lower() for o in options]:
        return [o.lower() for o in options].index(value)
    value = re.sub(r"^i couldn.t leave .*?\. i.d ", "", value)
    if "?" in text or re.search(r"\b(both|neither|don't|wouldn't|couldn't|not|instead of|can't|rather than|never)\b", value):
        return None
    words = set(re.findall("[a-z]+", value)) - STOP
    words -= set(options[0].lower().split()) & set(options[1].lower().split())
    matches = [i for i, opt in enumerate(options)
               if words & (set(opt.lower().split()) | set(CUES.get(opt, "").split("|")))]
    return matches[0] if len(matches) == 1 else None


@dataclass
class Bond:
    familiarity: int = 0
    tension: int = 0
    respect: int = 0
    openness: int = 0
    trust: int = 0

    def observe(self, text, cut):
        words = text.lower()
        challenge = any(w in words for w in ("disagree", "wrong", "unfair", "but ", "why "))
        reason = any(w in words for w in ("because", "since ", "what if", "even though"))
        self.familiarity += 1
        self.tension += 1 if challenge or cut else -1
        self.respect += int(reason)
        self.openness += int(reason and challenge)
        self.trust += int(reason or "i feel" in words or "i fear" in words)
        for key, value in asdict(self).items():
            setattr(self, key, min(9, max(0, value)))

    def direction(self, life):
        cues = []
        if self.familiarity >= 3:
            cues.append("Speak with familiarity.")
        if self.tension:
            cues.append("Make space for disagreement before defending yourself.")
        if self.respect:
            cues.append("Engage their reasoning as an equal.")
        if self.openness:
            cues.append("Identify a specific belief you might revise.")
        if self.trust >= 2:
            cues.append("If relevant you may confide: " + life.private)
        return " ".join(cues)
