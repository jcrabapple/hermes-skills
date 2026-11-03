# Worked Elevations

Three surface requests elevated on the axis where each had the largest gap, plus the trigger boundary. Load this with `skill_view` before drafting when the task resembles one of these shapes.

Source framing: Felix Rieseberg, *How to be more ambitious: A tutorial for humans with models* (Oct 2026), as distilled in `sammcj/agentic-coding` `Skills/ambitious-model-use`.

---

## 1. Altitude: quarterly business review

**Surface prompt:** "Make me a QBR deck from these numbers."

Gap: Altitude. The output is a document; the outcome is a decision about money and people.

**Elevated sequence:**

1. "Here is every data source I can get. Tell me what changed this quarter, why, and what we should do about it."
2. "Work out which three decisions are most urgent. Start drafting for/against arguments for each."
3. "The review exists so leadership catches problems early and moves money and people. Design a better way to do that than a quarterly deck. Show from our own history that it would have caught things sooner, and propose running it beside the current one for a quarter."

**Why it escalates:** step 1 removes the template as the unit of work and swaps in diagnosis. Step 2 names the decision as the deliverable. Step 3 changes the system that produces reviews at all, and asks for historical backtesting rather than a claim that it would work. Each step is checkable: data enumerated, three decisions named, a backtest that reproduces last year.

**Access it needs:** every data source, not the three metrics already on the slide. Flag missing sources before promising the diagnosis.

---

## 2. Depth: churn analysis

**Surface prompt:** "Analyse why users churn. I think onboarding is the problem."

Gap: Depth, plus a hypothesis handed to the model as fact.

**Elevated move:** run the Depth meta-prompt, then challenge the hypothesis: "We believe churn is an onboarding problem. Try to reproduce that from the raw data."

**What a complete answer contains:**

- raw event logs or database queries, not a dashboard screenshot
- statistical models or survival analysis, not a ranked list of guesses
- a simulation that reproduces the last year of churn
- the earliest unknown predictive signal, tested on held-out data
- an external validation metric or tool

**Why it escalates:** the user's belief becomes a hypothesis with a falsification test rather than context the model should agree with. Reproduction of a known year is the cheapest proof the method works before trusting it on the unknown part.

---

## 3. Range: homepage / creative work

**Surface prompt:** "Redesign my personal homepage."

Gap: Range. Also the noun is doing the thinking.

**Elevated approach:**

1. Replace the noun: "Create an experience that makes a busy visitor immediately understand what I do, trust me, and take one concrete action, in under 30 seconds."
2. Assemble the crew: "Apply what an editor, a narrative journalist and a motion designer each do to this page, with the tools each would use, including ones from outside web design such as Blender for a 3D environment. Then red-team it: find the reasons a visitor leaves."

**Why it escalates:** the deliverable becomes a 30-second change in a stranger's understanding, which is measurable. Each crew member carries a method and tool, and the red team is a check, not a persona.

**Failure mode to avoid:** asking the model to "be an editor" rather than to *do what an editor does*. The first yields prose about editorial thinking, the second yields a cut structure.

---

## Trigger boundary

| Request | Fires? | Why |
|---|---|---|
| "Help me be far more ambitious with the QBR — what should I ask for instead?" | yes | explicit ambition ask on a deliverable |
| "How would a top data scientist push this churn analysis?" | yes | expert-method ask, names the outside judge |
| "Which other fields or specialists should I pull in for this homepage?" | yes | range ask |
| "Rewrite this prompt so it's clearer for ChatGPT" | no | clarity rewrite, use `prompt-enhancer` |
| "Go deeper on this code review — check backoff cap too" | no | ordinary thoroughness on one review |
| "Critique the reasoning in this paragraph" | no | argument analysis, not task elevation |

Near misses share vocabulary ("deeper", "rewrite", "more ambitious") without the structural signal: a request to change what the AI is aiming at, not how politely it is asked.
