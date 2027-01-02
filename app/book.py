"""Opt-in snapshots. No caller explanations or chat transcripts are serialized."""
from dataclasses import asdict

from app.origins import ORIGINS
from app.roster import VOICES
from app.speech import Bond
from app.story import Path


def snapshot(call):
    return {
        "version": 1, "speaker": call.voice.name,
        "paths": {VOICES[i].name: list(p.choices) for i, p in call.paths.items()},
        "bonds": {VOICES[i].name: asdict(b) for i, b in call.bonds.items()},
        "alternate": call.alternate, "changed": call.alternate and call.changed,
    }


def restore(call, data):
    if not isinstance(data, dict) or data.get("version") != 1:
        return False
    paths, bonds = {}, {}
    try:
        speaker = next(i for i, v in enumerate(VOICES) if v.name == data["speaker"])
        for i, voice in enumerate(VOICES):
            choices = data["paths"].get(voice.name)
            if choices is not None:
                if not isinstance(choices, list) or len(choices) > 3 or any(
                        type(c) is not int or c not in (0, 1) for c in choices):
                    return False
                paths[i] = Path(ORIGINS[voice.name], choices.copy(), [""] * len(choices))
            values = data["bonds"].get(voice.name, {})
            if any(type(n) is not int or not 0 <= n <= 9 for n in values.values()):
                return False
            bonds[i] = Bond(**values)
    except (KeyError, TypeError, AttributeError, StopIteration):
        return False
    call.index, call.paths, call.bonds = speaker, paths, bonds
    call.history.clear()
    call.return_to_dawnkeeper = False
    call.rehearsing = call.in_story = False
    call.gathering = None
    call.alternate = bool(data.get("alternate") and speaker in paths and paths[speaker].complete)
    call.changed = bool(data.get("changed"))
    return True
