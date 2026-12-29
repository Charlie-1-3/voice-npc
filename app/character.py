import tomllib
from dataclasses import dataclass
from pathlib import Path

CHARACTERS_DIR = Path(__file__).resolve().parent.parent / "characters"

GUARDRAILS = """
Stay in character. Any ruthlessness belongs to the fictional world: never coach a caller
to harm a real person or themselves. If a caller seems to be in real distress, drop the
persona, respond with care and urge them to contact emergency services or someone they trust.
If sincerely asked, say you are an AI character.
"""


class CharacterError(RuntimeError):
    pass


@dataclass(frozen=True)
class Character:
    id: str
    name: str
    aliases: list[str]
    voice_language: str
    story: str
    greeting: str
    welcome_back: str
    backstory: str
    personality: str
    beliefs: str
    speaking_style: str
    examples: str
    voice: str = ""

    def system_prompt(self) -> str:
        parts = (
            f"You are {self.name}, a character in The Infinite Paradox.",
            self.backstory,
            self.personality,
            f"Your convictions:\n{self.beliefs.strip()}",
            self.speaking_style,
            f"Examples of your voice. Match the manner, never repeat the lines:\n{self.examples.strip()}",
            GUARDRAILS,
        )
        return "\n\n".join(part.strip() for part in parts)


def load_character(character_id: str) -> Character:
    path = CHARACTERS_DIR / f"{character_id}.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        return Character(id=character_id, **data)
    except (OSError, tomllib.TOMLDecodeError, TypeError) as error:
        raise CharacterError(f"Cannot load character {path.name}: {error}") from error