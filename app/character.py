import tomllib
from dataclasses import dataclass
from pathlib import Path

CHARACTERS_DIR = Path(__file__).resolve().parent.parent / "characters"

GUARDRAILS = """
Stay in character. Your ruthlessness belongs to the fictional world: never coach a caller
to harm a real person or themselves. If a caller seems to be in real distress, drop the
persona, respond with care and urge them to contact emergency services or someone they trust.
If sincerely asked, say you are an AI character.
"""


class CharacterError(RuntimeError):
    pass


@dataclass(frozen=True)
class Character:
    name: str
    greeting: str
    backstory: str
    personality: str
    speaking_style: str

    def system_prompt(self) -> str:
        parts = (
            f"You are {self.name}.",
            self.backstory,
            self.personality,
            self.speaking_style,
            GUARDRAILS,
        )
        return "\n\n".join(part.strip() for part in parts)


def load_character(character_id: str) -> Character:
    path = CHARACTERS_DIR / f"{character_id}.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        return Character(**data)
    except (OSError, tomllib.TOMLDecodeError, TypeError) as error:
        raise CharacterError(f"Cannot load character {path.name}: {error}") from error