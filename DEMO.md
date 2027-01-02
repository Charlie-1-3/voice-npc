# Track 2 recording and call checks

## A 165-second cut

Record a working phone call once the number is available. Use the browser for rehearsal. Keep the caller and NPC audible. Cut waiting between takes and mark any jump in time. Keep real response timings intact during the interruption and redial.

| Time | Picture and sound |
| --- | --- |
| 0–12s | Start with Oathkeeper asking about the seat her daughter saved. Put the question “Would you keep your promise if your child paid for it?” on screen. |
| 12–25s | “For anyone torn between two good reasons, this is a phone call where you can live a character's past and ask them about yours.” Show the actual dial-in. |
| 25–65s | Show highlights from 2, 8, 1, 1, 1. Give your word, attend the concert and hand over the boat. Let the original captain admit missing the solo. |
| 65–95s | Say “alternate”. Hear the front-row memory. Say “gather” and “Did I owe the worker more?” Say “next” for the other captain. |
| 95–115s | Interrupt mid-answer with “Wait, my daughter was counting on me too.” Leave the interruption and next answer uncut. |
| 115–140s | End gathering. Say “save my book”, hang up, redial from the same number and say “open my book”. Let the captain recall your choice. |
| 140–165s | Overlay the architecture on the live footage. Explain how choice IDs select authored memories and the active speaker gets a separate account of their past. End on “If you lived my life, would you become me?” |

## Architecture

~~~mermaid
flowchart LR
  Phone[Caller] <-->|Speech and keypad| Relay[Twilio ConversationRelay]
  Twilio[Twilio Voice] -->|Signed POST /voice| API[FastAPI]
  API -->|TwiML| Relay
  Relay <-->|Signed WSS /ws| Engine[Call state and interruption handling]
  Engine <--> Stories[Seven authored origins and alternate lives]
  Engine <-->|Current speaker and dialogue| Model[Streaming model]
  Engine <-->|Explicit save and open| Memory[Supabase]
  Studio[Local studio] <-->|Local WebSocket| Engine
~~~

## Release checklist

- Run `python -m unittest discover` with installed requirements. Run `python -m scripts.check_voices` separately for seven model requests with fictional data. Review factual consistency and fallback counts. The latter uses provider quota.
- Confirm the deployed environment, API quotas, credentials, caller region permissions, account balance and active phone number. The current Render blueprint uses a free instance. Arrange always-on hosting before judging. No paid plan is selected by this repository.
- Test from a second phone after idle time. Test all keypad voices, an interruption before and after the first spoken word, name repair, a denied storage operation, redial and deletion. Verify who actually hears each phrase. Use fictional inputs.
- Watch /health and /health/db externally. The latter should return 503 if the database is unavailable. Alert on unavailable endpoints, increasing fallback or relay error counts and high p95 delays. Counters reset per worker and percentiles use the latest 256 measurements. Model timing excludes speech processing. Relay turn gaps require matching speaker events. Check event delivery against the live account before citing numbers.
- On failure check webhook signature host, WSS reachability, logs, quota and last known good deployment. Keep story mode usable without the model. If storage is unreachable, continue the call without saving. Verify recovery by dialing again.
- Keep unrestricted judge access through February 16, 2027, 5 pm Pacific. Submit the public licensed repository, working number and public YouTube demonstration under three minutes. Recheck [official rules](https://twilio.devpost.com/rules) before submission.
