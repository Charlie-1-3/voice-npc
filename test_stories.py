import itertools
import unittest
from unittest.mock import AsyncMock, patch

from app.conversation import Conversation
from app.memory import CallerMemory
from app.origins import ORIGINS
from app.roster import VOICES
from app.story import Path
from scripts.fake_call import LocalStore


class Stories(unittest.TestCase):
    def test_every_route(self):
        self.assertEqual(set(ORIGINS), {v.name for v in VOICES})
        for name, origin in ORIGINS.items():
            self.assertEqual(len(origin.memories), 3)
            endings = set()
            for picks in itertools.product(range(2), repeat=3):
                with self.subTest(name=name, picks=picks):
                    path = Path(origin)
                    transcript = []
                    for pick, step in zip(picks, origin.memories):
                        self.assertIn(step.scene, path.scene())
                        answer = path.choose(str(pick + 1))
                        transcript.append(answer)
                        self.assertIn(step.effects[pick], answer)
                    self.assertTrue(path.complete)
                    self.assertIn(origin.confession, answer)
                    self.assertEqual("exactly as I did" in answer,
                                     all(i == m.lived for i, m in zip(picks, origin.memories)))
                    endings.add(tuple(transcript))
            self.assertEqual(len(endings), 8)


class StoryCalls(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.send = AsyncMock()
        self.c = Conversation(self.send, CallerMemory(LocalStore(), "test", None))

    async def test_pause_switch_resume(self):
        c = self.c
        await c.hear("Oath Keeper's story")
        await c.hear("I'm unsure")
        self.assertFalse(c.paths[1].choices)
        await c.hear("Option two, because I love school")
        await c.key("0")
        await c.key("3")
        await c.key("8")
        await c.key("1")
        await c.hear("Oathkeeper")
        await c.hear("resume story")
        self.assertIn("solo", self.send.call_args.args[0]["token"])
        await c.hear("repeat")
        self.assertEqual(c.paths[1].choices, [1])
        await c.hear("restart story")
        self.assertEqual(c.paths[1].choices, [])
        await c.hear("forget me")
        self.assertFalse(c.paths)
        self.assertFalse(c.in_story)

    async def test_dawnkeeper(self):
        c = self.c
        await c.hear("Dawn Keeper")
        self.assertEqual(c.voice.name, "Dawnkeeper")
        for expected in ("Starbreaker", "Dawnkeeper"):
            await c.key("0")
            self.assertEqual(c.voice.name, expected)
        await c.key("9")
        await c.key("8")
        await c.key("9")
        self.assertIn("crooked sun", self.send.call_args.args[0]["token"])
        for digit in "121":
            await c.key(digit)
        self.assertIn("judge approved", self.send.call_args.args[0]["token"])
        self.assertFalse(c.in_story)
        await c.key("1")
        await c.key("0")
        self.assertEqual(c.voice.name, "Oathkeeper")

    async def test_reflection(self):
        c = self.c
        await c.key("8")
        await c.hear("One because my mother matters")
        await c.hear("Let him take the praise")
        await c.key("2")
        self.assertFalse(c.in_story)
        async def model(prompt, messages):
            self.assertIn("my mother matters", messages[0]["content"])
            self.assertIn("Go north alone", messages[0]["content"])
            yield "I remember."
        with patch("app.conversation.stream_reply", model):
            await c.hear("Why did you leave?")
            await c.reply
        self.assertEqual(c.history[-1]["content"], "Starbreaker: I remember.")

class Studio(unittest.TestCase):
    def test_local_demo(self):
        from fastapi.testclient import TestClient
        from scripts.studio import app
        with TestClient(app) as client:
            self.assertIn("The Choices That Made Me", client.get("/").text)
            with client.websocket_connect("/call", headers={"origin": "http://127.0.0.1:8000"}) as ws:
                self.assertEqual(len(ws.receive_json()["roster"]), 7)
                ws.receive_json()
                for key, count in [("2", 0), ("8", 2), ("1", 2), ("0", 0),
                                   ("8", 2), ("2", 2), ("1", 0)]:
                    ws.send_text(key)
                    msg = ws.receive_json()
                    self.assertEqual(len(msg["options"]), count)
                self.assertIn("daughter", msg["token"])
