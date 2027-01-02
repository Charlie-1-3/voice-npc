import asyncio
import itertools
import os
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from app.conversation import Conversation
from app.lives import LIVES
from app.memory import CallerMemory, CallerStore
from app.monitor import CallTiming, summary
from app.origins import ORIGINS
from app.roster import VOICES, VOICE_KEYS
from app.speech import Bond, target
from scripts.fake_call import LocalStore


class Features(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.store = LocalStore()
        self.sent = AsyncMock()
        self.c = self.redial()
        self.requests = []

        async def fake(prompt, messages):
            self.requests.append((prompt, messages))
            yield "I remember."

        p = patch("app.conversation.stream_reply", fake)
        p.start()
        self.addCleanup(p.stop)

    def redial(self):
        return Conversation(self.sent, CallerMemory(self.store, "local", self.store.record))

    def last(self):
        return self.sent.call_args.args[0]["token"]

    async def test_all_56_histories(self):
        histories = set()
        for i, v in enumerate(VOICES):
            for picks in itertools.product(range(2), repeat=3):
                c = self.redial()
                await c.key(VOICE_KEYS[i])
                await c.key("8")
                for pick in picks:
                    await c.key(str(pick + 1))
                path = c.paths[i]
                await c.hear("alternate")
                self.assertTrue(c.alternate)
                histories.add(self.last())
                for pair, pick in zip(LIVES[v.name].beats, picks):
                    self.assertIn(pair[pick], self.last())
                if path.matches():
                    await c.hear("change the ending")
                    self.assertIn(LIVES[v.name].beats[-1][1-picks[-1]], self.last())
                await c.hear("What did that cost you?")
                await c.reply
                self.assertIn("alternate life", self.requests[-1][0])
                self.assertNotIn(path.origin.confession, str(self.requests[-1][1]))
                await c.hear("original")
                self.assertFalse(c.alternate)
                self.assertEqual(path.choices, list(picks))
        self.assertEqual(len(histories), 56)

    async def test_saved_paths_and_rule(self):
        c = self.c
        await c.hear("old keeper")
        await c.key("8")
        await c.hear("one because private explanation")
        self.assertIsNone(self.store.record)
        await c.hear("save my book")
        self.assertNotIn("private", str(self.store.record))
        await c.key("0")
        await c.hear("save my rule, be kind")
        c = self.redial()
        await c.hear("open my book")
        self.assertIn("solo", self.last())
        self.assertEqual(c.bonds[1].trust, 1)
        await c.hear("I'd go to her concert.")
        await c.key("1")
        await c.hear("alternate")
        await c.hear("save my book")
        self.assertEqual(self.store.record["rule"], "be kind")
        c = self.redial()
        await c.hear("open my book")
        self.assertIn("front row", self.last())
        await c.hear("forget me")
        self.assertIsNone(self.store.record)
        self.assertFalse(c.bonds)

    async def test_challenge_does_not_force_choice(self):
        await self.c.hear("Oathkeeper story")
        await self.c.hear("Why can't someone else run the ferry?")
        await self.c.reply
        self.assertIn("fictional dilemma", self.requests[-1][0])
        self.assertEqual(self.c.paths[1].choices, [])

    async def test_names_and_gathering(self):
        for alias, expected in [("star baker", 0), ("old keeper", 1), ("don weaver", 2),
                                ("amber heart", 4), ("truth seer", 5), ("don keeper", 6)]:
            self.assertEqual(target(alias)[0], expected)
        c = self.c
        await c.hear("dawn")
        self.assertIn("Dawnkeeper", self.last())
        await c.hear("talk to donkeepur")
        self.assertIsNotNone(c.pending)
        await c.hear("yes")
        self.assertEqual(c.index, 6)
        await c.hear("gather")
        await c.hear("I'm scared to fail.")
        await c.reply
        await c.hear("next")
        await c.reply
        self.assertEqual(c.index, 0)
        self.assertIn("Dawnkeeper", str(self.requests[-1][1]))
        await c.hear("end gathering")
        self.assertEqual(c.index, 6)

    async def test_delayed_and_cut(self):
        async def slow(*args):
            await asyncio.sleep(10)
            yield "stale"

        with patch("app.conversation.stream_reply", slow), patch("app.conversation.COVER_DELAY", .005):
            with patch("app.conversation.REPLY_LIMIT", .06):
                await self.c.hear("hello")
                await self.c.reply
                self.assertIn(LIVES["Starbreaker"].thinking, self.sent.call_args_list[0].args[0]["token"])
                self.assertIn(LIVES["Starbreaker"].recovery, self.last())
            await self.c.hear("one more")
            await asyncio.sleep(.02)
            await self.c.interrupt("")
        await self.c.hear("Stop. That's my family.")
        await self.c.reply
        self.assertIn("cut you off", self.requests[-1][0])
        self.assertNotIn("stale", str(self.sent.call_args_list))

    async def test_store_outage(self):
        with patch.dict(os.environ, CALLER_HASH_SECRET="local", SUPABASE_URL="https://example.test",
                        SUPABASE_SECRET_KEY="dummy"):
            store = CallerStore()
        try:
            with patch.object(store._client, "get", side_effect=httpx.ReadTimeout("offline")):
                disabled = await store.open("+12345678901")
                self.assertFalse(await disabled.save({"book": {}}))
        finally:
            await store._client.aclose()

    async def test_bad_book(self):
        self.store.record = {"book": {"version": 1, "speaker": "Dawnkeeper",
                                      "paths": {"Dawnkeeper": [2]}, "bonds": {}}}
        c = self.redial()
        await c.hear("open my book")
        self.assertIn("No readable", self.last())
        self.assertEqual(c.index, 0)

    async def test_scope_of_gathered_memories(self):
        c = self.c
        for digit in "28111":
            await c.key(digit)
        await c.hear("alternate")
        await c.hear("gather")
        await c.hear("Did you attend?")
        await c.reply
        self.assertIn("front row", self.requests[-1][0])
        self.assertNotIn("missed the solo", str(self.requests[-1][1]))
        await c.hear("next")
        await c.reply
        self.assertIn("missed the solo", str(self.requests[-1][1]))
        self.assertIn("Guest quotation", str(self.requests[-1][1]))

    async def test_all_options_and_negation(self):
        from app.speech import interpret
        for origin in ORIGINS.values():
            for step in origin.memories:
                for index, option in enumerate(step.options):
                    self.assertEqual(interpret(option, step.options), index)
        options = ORIGINS["Oathkeeper"].memories[1].options
        self.assertIsNone(interpret("I wouldn't go to the concert", options))
        self.assertIsNone(interpret("the concert or the worker", options))
        self.assertEqual(interpret("I'd go to my daughter's recital", options), 0)

    async def test_completed_call_no_implicit_disclosure(self):
        self.store.record = {"rule": "private rule", "book": {"version": 1}}
        c = self.redial()
        await c.hear("Hello")
        await c.reply
        self.assertNotIn("private rule", str(self.requests))
        await c.hear("open my book")
        self.assertIn("No readable", self.last())

    async def test_relay_memory_round_trip(self):
        with patch.dict(os.environ, CALLER_HASH_SECRET="local", SUPABASE_URL="https://example.test",
                        SUPABASE_SECRET_KEY="dummy"):
            store = CallerStore()
        await store._client.aclose()
        rows = []
        def respond(request):
            import json
            if request.method == "POST":
                rows[:] = [json.loads(request.content)]
            if request.method == "DELETE":
                rows.clear()
            return httpx.Response(200, json=rows)
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond),
                                     base_url="https://example.test") as client:
            store._client = client
            number = "+12345678901"
            first = Conversation(self.sent, await store.open(number))
            for digit in "981":
                await first.key(digit)
            await first.hear("save my book")
            self.assertNotIn(number, str(rows))
            second = Conversation(self.sent, await store.open(number))
            await second.hear("open my book")
            self.assertIn("stall", self.last())
            await second.hear("forget me")
            self.assertFalse(rows)

    async def test_disposition(self):
        bond = Bond()
        bond.observe("I disagree because I fear letting him down", True)
        self.assertEqual((bond.tension, bond.openness, bond.respect), (1, 1, 1))
        bond.observe("I feel hopeful", False)
        self.assertEqual(bond.tension, 0)
        self.assertIn(LIVES["Dawnkeeper"].private, bond.direction(LIVES["Dawnkeeper"]))


class Relay(unittest.TestCase):
    def test_signed_websocket(self):
        with patch.dict(os.environ, PUBLIC_HOST="test.example", TWILIO_AUTH_TOKEN="dummy",
                        SUPABASE_URL="https://example.test", SUPABASE_SECRET_KEY="dummy",
                        CALLER_HASH_SECRET="local"):
            from app.main import app, validator, public_host
        headers = {"x-twilio-signature": validator.compute_signature(f"wss://{public_host}/ws", {})}
        with TestClient(app) as client, client.websocket_connect("/ws", headers=headers) as ws:
            ws.send_json({"type": "setup", "from": "", "callSid": "local"})
            ws.send_json({"type": "dtmf", "digit": "9"})
            self.assertEqual(ws.receive_json()["lang"], "en-ZA")
            ws.send_json({"type": "interrupt", "utteranceUntilInterrupt": "I'm Dawnkeeper"})
            ws.send_json({"type": "prompt", "last": True, "voicePrompt": "story"})
            self.assertIn("crooked sun", ws.receive_json()["token"])
            ws.send_json({"type": "dtmf", "digit": "2"})
            self.assertIn("stall", ws.receive_json()["token"])

    def test_timing(self):
        clock = CallTiming()
        with patch("app.monitor.monotonic", side_effect=[1, 2, 2]):
            clock.event({"name": "clientSpeaking", "value": False})
            clock.prompt = 1.25
            clock.event({"name": "agentSpeaking", "value": True})
        self.assertIn("relay_turn_gap", summary()["milliseconds"])
