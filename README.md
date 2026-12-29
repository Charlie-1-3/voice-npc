# voice-npc
A multi-character voice universe where people don't just talk to AI: they encounter different
philosophies, face difficult choices, and shape a journey that remembers them.
\# The Infinite Paradox



A voice-first NPC universe you reach by phone. Built for the Twilio Voice AI Hackathon, Track 2.



\## Characters

\- \*\*Veyr, the Eternal Seeker:\*\* ambition, survival and the price of power.

\- \*\*Aruvan, the Keeper of Balance:\*\* duty, compassion and self-mastery.



\## On a call
- Say "let them debate whether mercy is weakness" to open the Arena, then argue or take a side.
\- Say a name, or "talk to Aruvan", to switch characters.

\- Say "begin the path" to face dilemmas whose outcomes depend on your earlier choices.

\- Say "forget me" to erase your record.



\## Stack

Twilio Conversation Relay, Python, FastAPI, Gemini (OpenAI-compatible API), Supabase.



\## Setup

1\. Use Python 3.12, then run `pip install -r requirements.txt`.

2\. Copy `.env.example` to `.env` and fill it in.

3\. Run this in the Supabase SQL Editor:

&#x20;  ```sql

&#x20;  create table public.callers (

&#x20;    id text primary key,

&#x20;    data jsonb not null,

&#x20;    updated\_at timestamptz not null default now()

&#x20;  );

&#x20;  alter table public.callers enable row level security;

&#x20;  grant select, insert, update, delete on public.callers to service\_role;

&#x20;  ```

4\. Run `uvicorn app.main:app --port 8000` and expose it with `ngrok http 8000`.

5\. Point your Twilio number's voice webhook (HTTP POST) to `https://<PUBLIC\_HOST>/voice`.



To test without a phone, run `python -m scripts.fake\_call`.



\## Privacy

The characters are AI. Phone numbers are stored only as keyed hashes. Recent conversation

lines and dilemma choices are saved to remember returning callers. Speech is processed by

Twilio and its speech providers, and text by the LLM provider, whose free tier may use it

to improve its products.



\## License

MIT

