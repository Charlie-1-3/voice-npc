"""Each memory has two possible consequences. The teller lived one of them."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Memory:
    scene: str
    options: tuple[str, str]
    effects: tuple[str, str]
    lived: int  # zero-based


@dataclass(frozen=True)
class Origin:
    title: str
    memories: tuple[Memory, ...]
    confession: str
    question: str
    echoes: tuple[str, str]  # first choice changes the stakes of the final scene


ORIGINS = {
    "Starbreaker": Origin("The peak without a name", (
        Memory("You're sixteen. Your mother sells her wedding chain to buy your climbing boots. The royal team offers you a place if you abandon the unmapped northern face.",
               ("Join the team", "Go north alone"),
               ("Your first wage buys back the chain. Your captain chooses every summit for you.",
                "You find a pass the maps missed. Your mother wears a bare neck to your sister's wedding."), 1),
        Memory("Years later, your climbing partner freezes halfway up a wall. You bring him down. At supper he tells everyone he rescued you. He's the only guide who knows the winter route.",
               ("Correct him in front of everyone", "Let him take the praise"),
               ("He admits it, then refuses to guide you. You spend three winters learning the route.",
                "They toast his courage. By dawn you've learned the last turn through the ice."), 1),
        Memory("You reach the northern peak. A storm erased the tracks. You have enough light to plant a royal beacon as proof or map a safer descent for the next climber.",
               ("Draw the descent", "Light the beacon"),
               ("A stranger gets home using your map. The court doubts you ever climbed.",
                "The court sings your name. Next winter another climber repeats every mistake you made."), 0),
    ), "I went north, let a liar have his applause, and drew the way down. I can live without witnesses. I still can't buy back that wedding day.",
       "Whose sacrifice would make you reconsider your ambition?",
       ("Your mother waits for a signal, wearing the chain you bought back.",
        "Your mother still tells the neighbours the chain was worth it, though she has no proof.")),
    "Oathkeeper": Origin("The last crossing", (
        Memory("Your father ferries a single night worker across the river for free. On his deathbed he asks you to keep the crossing. You've earned a place at a school upriver.",
               ("Give him your word", "Tell him you plan to leave"),
               ("The worker keeps her job. Your place at school goes to another child.",
                "You study by daylight. The worker walks two hours home in the dark."), 0),
        Memory("Years later you're home for the winter. The worker is waiting at the landing. Your daughter has her first solo tonight. She saved you a seat.",
               ("Go to the concert", "Row the worker home"),
               ("Your daughter finds you in the crowd. The worker spends the night at the mill.",
                "You hear the last note from outside. Your daughter stops saving you a seat."), 1),
        Memory("The mill offers a paid boatman if you give up the family boat. Your father's initials are carved into the tiller. The worker asks if she'll still get home.",
               ("Hand over the boat", "Row every night yourself"),
               ("The new boatman arrives on time. Your daughter teaches you the song by the river.",
                "From then on, no crossing is missed. Your daughter learns to come home without looking for you."), 0),
    ), "I promised my father, missed the solo, then gave away his boat. For years I thought a promise had to hurt me to count. My daughter paid for that belief.",
       "Which part of a promise could someone else carry?",
       ("You can still feel your father squeezing your hand when you said yes.",
        "You never gave your father your word. The mill is asking you to decide freely now.")),
    "Dawnweaver": Origin("The stolen sunrise", (
        Memory("In a valley with two hours of sun, you build a mirror to light the school. Your teacher wants another winter of tests. The children are learning to read by touch.",
               ("Test it in secret", "Try it in one classroom"),
               ("You catch a flaw. The youngest class loses a winter of reading.",
                "Children read until dusk. A hot spot scorches a desk and the teacher confiscates the mirror."), 1),
        Memory("A glazier solves the heat problem. She asks you to keep the design private until she earns back the cost. Three villages are asking for plans.",
               ("Wait for her first sales", "Publish tonight"),
               ("She pays her apprentices. Two villages spend another season in shadow.",
                "Mirrors bloom across the valley. The glazier has to dismiss her apprentices."), 1),
        Memory("A child turns a mirror into a lantern. The guild offers you a laboratory if you sign as sole inventor.",
               ("Take the laboratory", "Open a workshop with the child"),
               ("You can test a hundred ideas. The child's name disappears from the drawings.",
                "Your roof leaks. On opening day the glazier arrives with two former apprentices and a list of terms."), 1),
    ), "I tried the mirror, shared the plans too soon, and opened the workshop. I love a first attempt. Now the people who bear its risks get a key.",
       "Who deserves a say in your next experiment?",
       ("The child was in the class that lost a winter waiting for you.",
        "The child points to a black mark on the desk. It gave her the idea.")),
    "Stormwarden": Origin("The second boat", (
        Memory("You're a shipwright's apprentice. A rescue ship needs to leave before high tide. The second lifeboat leaks. Repairs will take an hour.",
               ("Delay the ship", "Sail with one lifeboat"),
               ("The tide turns. A fishing crew spends another night stranded.",
                "The crew gets home. You spend the voyage counting who would fit in the one good boat."), 0),
        Memory("The harbour council blames your yard for delays. A merchant offers to pay for spare boats if his ships get first rescue rights.",
               ("Accept his terms", "Pool the fishers' wages"),
               ("Every deck has a spare. Poor crews wait behind merchant flags.",
                "Each family gives up a week's pay. Every ship gets the same rescue rights."), 1),
        Memory("Your apprentice has built a folding lifeboat. It passed every harbour test. Tonight the sea is rough and a distress bell sounds.",
               ("Launch it alongside the old boat", "Wait for calm water trials"),
               ("The hinge jams. The old boat brings both crews home. At dawn your apprentice fixes the hinge.",
                "The old boat makes two trips. By morning your apprentice has packed his tools."), 0),
    ), "I missed the tide, asked families for their wages, then launched two boats together. I learned to give courage a way home.",
       "What backup would let you take a risk today?",
       ("The distress bell belongs to the very crew you once left stranded overnight.",
        "You recognize the crew you once brought home with a single lifeboat.")),
    "Emberheart": Origin("A chair by the fire", (
        Memory("You're new in town. The baker slipped you bread when you were hungry. Now he wants you to say he was with you when he skipped his kitchen shift.",
               ("Cover for him", "Tell the kitchen the truth"),
               ("He keeps his place. The cook works a double shift without an apology.",
                "He loses a week's meals. The cook invites you to share hers."), 0),
        Memory("Years later you run the kitchen. There's one bowl left. The baker's son has eaten today. A stranger at the door hasn't. You promised the boy supper.",
               ("Serve the boy", "Serve the stranger"),
               ("The boy trusts you. The stranger leaves before you can learn her name.",
                "The boy goes home angry. The stranger stays to wash every pot."), 1),
        Memory("The baker stole flour for his family. The cook wants him banned. You can offer him your own paid shifts to work off the debt.",
               ("Give him your shifts", "Let the ban stand"),
               ("He repays the kitchen. You borrow money for rent.",
                "Your wages are safe. His son still waits outside at closing time."), 0),
    ), "I lied for a friend, fed a stranger, then paid for my friend's second chance. It took me years to see the difference between forgiving a debt and handing it to the cook.",
       "When you protect someone, who picks up the cost?",
       ("The cook reminds you she already paid for one of his mistakes.",
        "The cook offers you half her dinner again while you decide.")),
    "Truthseer": Origin("The white line", (
        Memory("You're judging a race for a scholarship. Your sister steps over the starting line. Only you see it. She spent two years training before dawn.",
               ("Call the foul", "Let the race stand"),
               ("Your sister stops speaking to you. The runner beside her gets a clean start.",
                "Your sister wins. The runner beside her asks why you looked away."), 0),
        Memory("Next season a deaf runner misses the starting bell. The rules forbid a second start. Your sister is watching.",
               ("Keep the result", "Restart with a flag"),
               ("The winner keeps her time. The deaf runner never returns.",
                "Everyone sees the flag. The first winner loses the rerun and appeals."), 1),
        Memory("A runner files a formal complaint. The appeal board offers you a permanent seat if you hide the runner's appeal. Publishing both records could end your career.",
               ("Publish both records", "Take the seat and change future rules"),
               ("You lose your whistle. Next year the runners write the starting rules together.",
                "Every race now starts with a flag. The runner is still waiting for an answer."), 0),
    ), "I ruled against my sister, restarted the race, and published both records. The hardest call was admitting that a rule I enforced had shut someone out.",
       "When would you change a rule you had already enforced?",
       ("Your sister breaks her silence to ask why the public cannot see both records.",
        "Your sister quietly reminds you that you once hid a result for her.")),
    "Dawnkeeper": Origin("The Light That Remained", (
        Memory("Every morning before school, you paint a sunrise on a paper lantern. Your best friend paints one on a dare and wins the festival. A judge holds yours up. The crowd laughs at your crooked sun.",
               ("Ask your friend to teach you", "Practise alone before dawn"),
               ("She steadies your wrist. Each time she says well done, you wonder if she means it.",
                "Your circles grow steady. Your friend stops coming by, thinking you blame her."), 0),
        Memory("Three years later you enter again. The judge writes, Some hands are meant for other work. For a week you can't even open the paint box. Tomorrow is the last day to renew your stall.",
               ("Spend your savings to keep the stall", "Let the stall go"),
               ("You keep your place. On market days you sell blank paper and hide the paintings under the counter.",
                "Someone else hangs a sign over your door. For a year you don't touch a brush."), 1),
        Memory("A little boy finds your first crooked sun. He says it looks like the sun is climbing out of bed. He wants you to paint one beside him at the festival. The same judge will be there.",
               ("Paint beside him in public", "Invite him to paint at home instead"),
               ("Your hand shakes. The boy tilts his sun to match yours. You laugh so hard you spill the yellow.",
                "You paint until dark together. When the festival bells ring, you still wish you'd gone."), 0),
    ), "I asked my friend for help. I gave up my stall. Then I sat beside that boy. I still looked up to see if the judge approved. I wish I could tell you I didn't. But I remember the boy's sun better than the judge's face.",
       "What did you love about it before anyone graded you?",
       ("Your friend has saved you a seat and brought the brush you shared.",
        "Across the square your friend raises a hand. You'd forgotten how much you missed her.")),
}
