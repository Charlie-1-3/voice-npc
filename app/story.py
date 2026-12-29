import tomllib
from dataclasses import dataclass, field
from pathlib import Path

STORIES_DIR = Path(__file__).resolve().parent.parent / "stories"


class StoryError(RuntimeError):
    pass


@dataclass(frozen=True)
class Choice:
    id: str
    label: str
    effects: dict[str, int]
    sets: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Scene:
    id: str
    text: str
    choices: list[Choice]
    requires: list[str] = field(default_factory=list)
    forbids: list[str] = field(default_factory=list)


@dataclass
class PathState:
    traits: dict[str, int] = field(default_factory=dict)
    flags: list[str] = field(default_factory=list)
    decisions: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Story:
    titles: dict[str, str]
    scenes: list[Scene]

    def next_scene(self, state: PathState) -> Scene | None:
        flags = set(state.flags)
        return next(
            (
                scene
                for scene in self.scenes
                if scene.id not in state.decisions
                and flags.issuperset(scene.requires)
                and flags.isdisjoint(scene.forbids)
            ),
            None,
        )

    def choose(self, state: PathState, scene: Scene, choice: Choice) -> None:
        state.decisions[scene.id] = choice.label
        state.flags.extend(choice.sets)
        for trait, change in choice.effects.items():
            state.traits[trait] = state.traits.get(trait, 0) + change

    def title(self, state: PathState) -> str:
        return self.titles[max(self.titles, key=lambda trait: state.traits.get(trait, 0))]


def load_story(story_id: str) -> Story:
    path = STORIES_DIR / f"{story_id}.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        scenes = [
            Scene(choices=[Choice(**c) for c in scene.pop("choice")], **scene)
            for scene in data["scene"]
        ]
        return Story(titles=data["titles"], scenes=scenes)
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError) as error:
        raise StoryError(f"Cannot load story {path.name}: {error}") from error