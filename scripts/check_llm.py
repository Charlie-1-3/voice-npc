from app.character import load_character
from app.config import require_env
from app.llm import stream_reply

character = load_character(require_env("CHARACTER"))

for token in stream_reply(character.system_prompt(), "Is kindness a weakness?"):
    print(token, end="", flush=True)
print()