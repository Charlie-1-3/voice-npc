import asyncio
import os
import unittest
from unittest.mock import AsyncMock, patch
from xml.etree import ElementTree

from app.conversation import Conversation
from app.memory import CallerMemory
from scripts.fake_call import LocalStore


class Calls(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.sent = AsyncMock()
        self.store = LocalStore()
        self.call = Conversation(self.sent, CallerMemory(self.store, "id", None))
        self.requests = []

        async def model(prompt, history):
            self.requests.append((prompt, history))
            yield "Wait. "
            yield "Why?"

        fake = patch("app.conversation.stream_reply", model)
        fake.start()
        self.addCleanup(fake.stop)

    async def test_flip(self):
        await self.call.hear("I promised to stay.")
        await self.call.reply
        await self.call.interrupt("Wait.")
        await self.call.key("0")
        self.assertIn("promise", self.sent.call_args.args[0]["token"])
        await self.call.hear("My brother did.")
        await self.call.reply
        prompt, history = self.requests[-1]
        self.assertIn("Oath", prompt)
        self.assertIn("promised", history[0]["content"])
        self.assertNotIn("Why", history[1]["content"])
        self.assertEqual(self.sent.call_args.args[0]["lang"], "en-IN")

    async def test_cancel(self):
        async def slow(*args):
            yield "Hello"
            await asyncio.sleep(30)
        with patch("app.conversation.stream_reply", slow):
            await self.call.hear("One")
            await asyncio.sleep(0)
            task = self.call.reply
            await self.call.interrupt("")
            self.assertTrue(task.cancelled())
            self.assertEqual(len(self.call.history), 1)

    async def test_rehearse(self):
        await self.call.key("7")
        await self.call.hear("You're my brother.")
        await self.call.reply
        self.assertIn("Play the person", self.requests[-1][0])
        await self.call.hear("end rehearsal")
        await self.call.reply
        self.assertFalse(self.call.rehearsing)
        self.assertIsNone(self.store.record)

    async def test_return(self):
        await self.call.hear("Save my rule, keep promises.")
        self.assertEqual(self.store.record, {"rule": "keep promises."})
        other = Conversation(self.sent, CallerMemory(self.store, "id", self.store.record))
        await other.hear("test my rule")
        await other.reply
        self.assertIn("keep promises", self.requests[-1][1][0]["content"])
        await other.hear("forget me")
        self.assertIsNone(self.store.record)

    async def test_twiml(self):
        with patch.dict(os.environ, PUBLIC_HOST="test.example", TWILIO_AUTH_TOKEN="test",
                        SUPABASE_URL="https://test.example", SUPABASE_SECRET_KEY="test",
                        CALLER_HASH_SECRET="test"):
            from app.main import voice, validator, public_host
        req = AsyncMock()
        req.form.return_value = {}
        req.headers = {"X-Twilio-Signature": validator.compute_signature(
            f"https://{public_host}/voice", {})}
        relay = ElementTree.fromstring((await voice(req)).body).find("./Connect/ConversationRelay")
        self.assertEqual(relay.get("dtmfDetection"), "true")
        self.assertEqual(relay.get("reportInputDuringAgentSpeech"), "any")
        self.assertEqual(len(relay.findall("Language")), 7)
        self.assertEqual(relay.find("Language[@code='en-ZA']").get("voice"), "Ayanda-Neural")
