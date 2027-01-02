# The Choices That Made Me

**Talk to a character, or live through the choices that made them who they are.**

Your daughter saved you a seat for her first solo. Across the river, a worker waits for the last ferry. You promised your dying father you would keep that crossing running. Which way do you go?

Oathkeeper remembers that night. Choose for yourself, then ask her what she did and whether she would do it again.

A voice-first experience for the Twilio Voice AI Hackathon, Track 2. Built with Twilio ConversationRelay, FastAPI and a streaming language model.

Start with [RUN_AGENT.txt](RUN_AGENT.txt) for a local browser demo or terminal setup. Stories work without credentials.

## Two ways to meet a character

Ask a real question immediately or press 8 to enter the current speaker’s past. Each origin has three decisions. Your first choice returns in the final scene. The speaker reveals their own decisions and asks what you would carry into your life. Continue talking about the differences or try another path.

Use 1 or 2 in a story, 9 to repeat and 0 to pause. Progress lasts for the call unless you explicitly save a book. Say “restart story” to start over. Outside a story use the dial guide below.

## Dial guide

| Key | Voice | What they protect |
| --- | --- | --- |
| 1 | Starbreaker, solitary climber | Ambition without applause |
| 2 | Oathkeeper, ferry captain | Promises others rely on |
| 3 | Dawnweaver, inventor | Freedom to experiment |
| 4 | Stormwarden, shipwright | Security for dependants |
| 5 | Emberheart, kitchen keeper | Loyalty to your people |
| 6 | Truthseer, referee | Fairness to strangers |
| 9 | Dawnkeeper, lantern painter | Hope through self-doubt |

**Dawnkeeper / The Light That Remained**. A judge's remark silences a diligent painter for a year. A child sees something in the painting that the judge missed. Would you pick up the brush again in front of the same crowd? Press **9**, then **8** to play. Afterward, try asking "Did you still want the judge to like it?"

Say a name or press a key. Zero or “other side” swaps within each pair. From Dawnkeeper, zero brings in Starbreaker and a second zero brings Dawnkeeper back. Each arrival has a scripted question. Answer it and the new voice uses the shared conversation. Star or “help” lists controls.

Seven or “rehearse” starts an imagined conversation. Identify the other person and speak to them. Say “end rehearsal” for feedback. “Save my rule” followed by a sentence updates just the saved rule. “Test my rule” asks for a counterexample. “Forget me” deletes the record.

## Meet the life you chose

Try Oathkeeper with **2, 8, 1, 1, 1**. You attend the concert. She missed it.

- **Alternate** or **#** after a story opens your version of that life. Each of the seven characters has eight authored routes. If you chose exactly as they did, say **change the ending** to reverse only the final decision. **Original** takes you back.
- **Gather** brings together two opposing voices. From an alternate life, it brings in the original. Ask a question, then say **next** or press **#** to hear a reply from the other participant. Say **end gathering** when done. The caller controls each handoff.
- **Save my book** snapshots the current speaker, each path and relationship counters. **Open my book** restores that snapshot, replacing the current session. Save again to update it. The browser and terminal store it only through simulated redials in one session.
- **Forget me** clears the session and requests deletion of both the saved book and rule. The caller hears whether storage was available.
- During a decision, try a phrase such as “I'd go to the concert” or ask “Why can't someone else row?” The local choice parser handles numbers, spoken options and keywords. A question can start a model discussion without advancing the scene. The authored story still has two decisions per scene.

The author writes the consequences. The model improvises dialogue within the active history. A small set of conversational cues adjusts familiarity, trust, tension, respect and openness. These are fictional relationship mechanics. The thinking line starts after 1.5 seconds without a token and the model turn has a five-second budget. The original and alternate share a voice and use spoken introductions in a gathering.

See [the recording plan and release checks](DEMO.md) for the call flow, architecture, monitoring and tests.

## Why this design

[Schwartz’s values research](https://scholarworks.gvsu.edu/orpc/vol2/iss1/11/) describes compatible and competing motives. These seven fictional perspectives are design choices. A caller can value achievement and benevolence simultaneously. Loyalty versus impartiality explores tension within caring itself. No personality score is inferred.

## Try Oathkeeper?s story

1. Select **Oathkeeper** or press **2**, then **8**.
2. Give your father your word (**1**), go to the concert (**1**) and hand over the boat (**1**).
3. When Oathkeeper reveals where you parted ways, ask ?What did your daughter learn from watching you keep that promise??
4. Bring a dilemma of your own. Press **0** to hear Starbreaker challenge your assumptions.

## Setup


1. Use Python 3.12, then run `pip install -r requirements.txt`.

2. Copy `.env.example` to `.env` and fill it in.

3. Run this in the Supabase SQL Editor:

```sql

create table public.callers (

  id text primary key,

  data jsonb not null,

  updated_at timestamptz not null default now()

);

alter table public.callers enable row level security;

grant select, insert, update, delete on public.callers to service_role;

```

4. Run `uvicorn app.main:app --port 8000` and expose it with `ngrok http 8000`.

5. Point your Twilio number's voice webhook (HTTP POST) to `https://<PUBLIC_HOST>/voice`.




Run python -m unittest discover for mocked checks or python -m scripts.fake_call for a live model with temporary local memory. The simulator accepts /call and /exit.

## Privacy

Twilio and speech providers process audio. The model provider receives conversational text. Check provider retention settings before inviting callers. The app keeps up to 20 recent messages in call memory. Supabase stores an optional rule and an optional book under a keyed phone number hash. The book excludes transcripts and explanations. Anyone using the same number can request its contents. Caller ID is not authentication. Avoid sensitive rules and shared numbers. Old story records are ignored and remain until replaced or deleted.
