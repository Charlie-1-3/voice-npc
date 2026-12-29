import re

from app.character import Character, load_character

OPENING = (
    "Welcome to the Infinite Paradox, where AI characters remember your number and your "
    "choices. Say forget me to erase that. Speak to Veyr, who seeks power, or Aruvan, who "
    "keeps the balance, or say enter the arena."
)
WELCOME_BACK = (
    "Welcome back to the Infinite Paradox. Veyr and Aruvan remember you. "
    "Name one, or say enter the arena."
)
ASK = (
    r"(?:talk to|talk with|speak to|speak with|switch to|go to|take me to|bring in|bring back|"
    r"let me hear|summon|choose|pick|i'll take|get me|give me)"
)


class Roster:
    def __init__(self, character_ids: list[str]) -> None:
        self.characters = [load_character(i.strip()) for i in character_ids]

    def requested(self, text: str) -> Character | None:
        """A name counts as a request only after an asking phrase or on its own."""
        said = text.lower().strip(" .!?")
        for character in self.characters:
            names = "|".join(map(re.escape, character.aliases))
            asked = re.search(rf"\b{ASK}\s+(?:the )?(?:{names})\b", said)
            alone = re.fullmatch(rf"(?:the )?(?:{names})(?:,? please)?", said)
            if asked or alone:
                return character
        return None