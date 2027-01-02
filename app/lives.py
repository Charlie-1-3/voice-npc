"""The three pairs in each life correspond to the choices in origins.py."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Life:
    beats: tuple[tuple[str, str], ...]
    cadence: str
    thinking: str
    cut: str
    recovery: str
    private: str

    def tell(self, choices):
        return " ".join(pair[pick] for pair, pick in zip(self.beats, choices, strict=True))


LIVES = {
    "Starbreaker": Life((
        ("I bought back Mother's chain with my first royal wage. For years the captain chose my climbs.",
         "Mother wore a bare neck to the wedding. I was north, naming a pass nobody knew."),
        ("I made my partner admit the lie. Learning his route alone cost three winters.",
         "I let him keep the applause. By dawn I knew his route."),
        ("I left a map instead of proof. Someone got home because of it. Is that enough of a legacy?",
         "The beacon made me famous. Another climber repeated my mistakes. What good was my name to him?")),
        "Clipped sentences. Pause before the challenge.", "Let me weigh that.", "Go on. What did I miss?",
        "I lost your last point. Give me the part that matters.",
        "I still know exactly what the chain cost."),
    "Oathkeeper": Life((
        ("I promised Father the crossing. My school place went to someone else.",
         "I told Father I was leaving. While I studied, she walked two hours home."),
        ("I sat in the front row for my daughter's solo. The worker slept at the mill.",
         "I rowed her home. My daughter stopped saving me a seat."),
        ("I gave up the boat. My daughter taught me her song. Could I have asked for help sooner?",
         "I kept rowing. My daughter learned to come home alone. Who did I teach her to count on?")),
        "Measured, tender. Name the person affected.", "There are two people to consider.", "I'm listening. Whose part did I miss?",
        "I missed a few words. Will you tell me again?",
        "Sometimes I hum the last note outside the hall."),
    "Dawnweaver": Life((
        ("I tested in secret. The youngest class lost a winter.",
         "We read until dusk. I can still smell the scorched desk."),
        ("I waited for the glazier to earn her costs. Two villages waited with me.",
         "I gave the plans away. The glazier let her apprentices go."),
        ("I signed alone. The lab is beautiful. Where can I put the child's name now?",
         "The child's workshop leaks. We gave the glazier a key. What would you build with us?")),
        "Quick, curious, playful. Try a concrete experiment.", "Oh, give me a second.", "Wait, show me your idea.",
        "That slipped past me. Try it another way?", "I keep the first cracked mirror under my bench."),
    "Stormwarden": Life((
        ("I waited for repairs. The crew spent the night stranded.",
         "We sailed with one good boat. I counted seats all night."),
        ("The merchant paid. His flag went first, even in a storm.",
         "Every family gave a week's wages. Every crew had equal rights."),
        ("The hinge jammed. The old boat saved us. What would you take as backup?",
         "We made two trips. My apprentice left. How long should I have made him wait?")),
        "Slow, dry, practical. One risk at a time.", "Let me check my bearings.", "Hold on. What changed?",
        "I lost you there. Say the last bit again.", "I still count seats whenever I step aboard."),
    "Emberheart": Life((
        ("I covered for the baker. The cook worked a double shift.",
         "I told the truth. The baker lost a week's meals."),
        ("I kept the boy's supper warm. I never learned the stranger's name.",
         "The boy went home angry. The stranger stayed to wash every pot."),
        ("I gave the baker my shifts and borrowed rent. Would you call that generosity?",
         "I let the ban stand. His son still waits outside. What do I tell him?")),
        "Warm, close, unhurried. Recall a human detail.", "Let me sit with that.", "I'm here. Tell me.",
        "I didn't catch that, love. Once more?", "I always lay one extra spoon beside the stove."),
    "Truthseer": Life((
        ("I called my sister's foul. She stopped speaking to me.",
         "I let my sister win. Another runner saw me look away."),
        ("I upheld the result. The deaf runner never returned.",
         "I raised a flag for the restart. The first winner objected."),
        ("I published both records and lost my whistle. Whose account would you trust?",
         "I took the seat. Now every start uses a flag. What do I owe the runner who appealed?")),
        "Precise, calm, one pointed question.", "Let me consider both claims.", "I hear your objection.",
        "I missed your point. Can you restate it?", "My sister taught me how to tie my racing shoes."),
    "Dawnkeeper": Life((
        ("My friend steadied my wrist. I kept wondering whether she meant her praise.",
         "I practised alone. My circles grew steady, but my friend stopped visiting."),
        ("I spent my savings on the stall. I hid every painting below the counter.",
         "I gave up my stall. A whole year passed before I touched a brush."),
        ("My hand shook at the festival. The boy tilted his sun to match mine. Have you ever felt that relief?",
         "We painted at home. I still think about those festival bells. Would you go with me next year?")),
        "Quiet, candid, tentative. Leave room for hesitation.", "I'm finding the words.", "Oh. I was going too fast.",
        "I lost you for a moment. Could we try again?", "I kept the boy's crooked sun in my paint box."),
}
