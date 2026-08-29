---
name: hiring-manager-prep
description: >-
  Prepare for a specific meeting with a named individual during a job interview
  process. Researches the company and interviewer, surfaces the user's existing
  prep materials, and synthesizes a time-bounded strategy with prioritized talking
  points, tailored questions, and posture guidance.
author: Hermes
tags: [interview, career, prep, research]
---

# Hiring Manager Meeting Prep

## When to Use This Skill

Use this when the user has a scheduled call or meeting with a specific person
(named or identified by role) during an interview process and asks for prep help.

**Triggers:**
- "I have a meeting with [name] on [day/time]"
- "Help me prepare for my interview with [person]"
- "[Name] is the [role], what should I know?"
- "I have a [length]-minute call with the hiring manager"
- "I have back-to-back interviews with [Name1] and [Name2]"
- Any mention of an upcoming interview meeting with a named individual
- Any mention of multiple interviews in one session (technical + behavioral, etc.)

**Do NOT use when:**
- The user just wants resume tailoring (use `tailored-resume-generator`)
- The user just wants general interview tips with no specific person or meeting
- The user wants practice interview questions without context research

## Workflow

### Phase 1: Research

#### 1A. Company Intelligence

Research these facets about the company:

- **Funding & valuation**: Recent rounds, lead investors, valuation trajectory.
  Search: `"[Company] funding valuation [year]"`
- **Revenue & growth**: ARR, growth rate, headcount trajectory.
  Search: `"[Company] revenue [year]"`
- **Product & market**: What they build, who buys it, competitive landscape.
  Extract from their careers page and about page.
- **Recent news**: Any major announcements, product launches, or press in the last 30-90 days.
  Search: `"[Company] [year] news"`
- **Size & stage**: Employee count, org chart, stage (seed/series/growth/public).
- **Culture signals**: Check their careers page for "why work here" messaging.

Search queries to run:
```
"[Company] funding valuation [year]"
"[Company] revenue [year] annualized"
"[Company] careers"
"[Company] [year] news announcement"
```

Use `web_extract` on the careers page for benefits/culture signals.

#### 1B. Interviewer Intelligence

For the named interviewer, research:

- **Current role**: Exact title, what they own, how long they've been there.
- **Career path**: Previous roles and companies — especially if they built similar teams elsewhere.
  Search: `"[Name] [Company] LinkedIn"`
- **Education**: Signals rigor and values (CS degree from CMU is different from bootcamp grad).
- **What they write/post about**: Are they on LinkedIn? Do they talk about specific topics?
- **What they're building**: If they're VP of CS & Support at a scaling company, they're likely
  hiring to build an organization, not staff a BAU team.
- **Pattern recognition**: Stack Overflow → developer-community DNA. HockeyStack → B2B SaaS
  analytics. What does their career arc tell you about what they value?

Search queries:
```
"[Name] [Company] VP" or role title
"[Name] LinkedIn"
"[Name] previous role [Company]"
"[Name] background career"
```

If search results are limited, use `web_extract` on their LinkedIn profile page
or any bio/profile pages (Crunchbase, The Org, etc.).

#### 1C. User's Own Materials

Before writing anything, **search for the user's existing prep materials**:

```python
# Search patterns
paths = [
    "~/Documents/Obsidian Vault/Jobs/{Company}/*",
    "~/Documents/Obsidian Vault/Jobs/*",
    "~/Documents/*{company}*",
    "~/Documents/*interview*",
    "~/Documents/*resume*",
]
```

Look for:
- Study guides or comprehensive prep notes they've already written
- Salary targets and negotiation strategy
- Resume-to-JD talking point mappings
- Past interview lessons or take-home assignment reflections
- Glossaries or brush-up resources they compiled

Read these files and **weave their content into the prep output**. Do not
just list them as references — actively quote and integrate their own preparation
into the talking points.

### Phase 2: Synthesize

#### 2A. Executive / Final Round Interviews

When the final round is a short call (10–20 min) focused on "communication," "executive presence," or "product understanding" — this is a different game from earlier rounds:

**What they're really evaluating:**
- Can this person represent the company to enterprise customers and internal leadership?
- Do they understand the product strategically, not just tactically?
- Can they communicate clearly and concisely under time pressure?

**Prep focus:**
- Build a **layered product understanding** (one-sentence → strategic → business model → moat) — not feature listing
- Know the **competitive landscape** and how the company positions against alternatives
- Track **recent product milestones** (last 30–60 days) — shows genuine engagement
- Prepare **structured answer frameworks** (lead with the answer, then support — don't build up)
- Practice **concision** — a candidate who says three things clearly is remembered; one who rapid-fires ten is forgotten

**Posture:**
- This is a confidence check, not a knowledge test. They already like you — you passed earlier rounds.
- Pause before answering. Silence is fine.
- Connect tactical details to business outcomes.
- Don't try to be comprehensive. Be memorable on 2–3 points.

#### 2B. Multi-Interview Sessions

When the user has back-to-back interviews (e.g., technical + behavioral, or
multiple interviewers in one block), treat each as a separate prep unit within
one output document:

1. **Run Phase 1 research once** — company intel is shared across all sessions.
   Interviewer intel is per-person.
2. **Create one consolidated output file** with a clear schedule table at the top.
3. **Each interview gets its own section** with its own meeting context, talking
   points, time budget, and posture guidance.
4. **Tailor talking points to the interviewer's role** — a technical interviewer
   gets scenario-based prep and debugging frameworks; an ops/hiring-manager
   interviewer gets builder narratives and process questions.
5. **Questions to ask should differ per interviewer** — never repeat the same
   question across two interviewers in the same session.
6. **Offer a single mock interview** covering the highest-stakes session
   (usually the technical one).

**Interview type → prep focus mapping (see Section 2A for Executive/Final Round):**
| Interview type | Prep focus | Time Allocation |
|---------------|-------|-----------------|
| Technical | Scenario walkthroughs, live debugging, code repros, architecture triage | 60-70% on scenarios, 20% on talking points, 10-20% on questions |
| Hiring Manager | Builder narratives, cross-functional coordination, culture fit | 40% talking points, 30% questions, 20% listening |
| Ops & Coordination | Process building, incident communication, team scaling | 50% talking points, 30% questions, 20% listening |
| Behavioral / Panel | STAR stories, leadership examples, composure under pressure | 50% stories, 30% questions, 20% listening |
| Recruiter / TA Screen | Background walkthrough, salary alignment, logistics | 60% background, 20% questions, 20% logistics |
| Executive / Final Round | Communication clarity, executive presence, strategic product understanding | 60% concise answers to their questions, 25% posture/tone, 15% questions |

#### 2C. Understand the Meeting Context

Key dimensions to assess from the research:

1. **What stage is the company at?** Seed/Series A → you're an early hire building processes.
   Growth stage ($10-50M ARR, scaling fast) → you're joining an existing team under construction.
   Late stage → more defined role, less ambiguity.

2. **What is the interviewer building?** Are they hiring their first support hire? Expanding
   a team? The first person in a new function? This determines the framing.

3. **What is the time budget?** A 20-minute screen is different from a 45-minute deep dive
   or a 60-minute panel. Be ruthless about what fits.

4. **What role is the interviewer?** Hiring manager vs. recruiter screen vs. peer interview
   vs. executive round — each demands a different posture.

#### 2D. Identify the Interviewer's Subtext

Reading between the lines of what they're likely looking for:

- **Builder at heart** → they want someone who constructs playbooks, not just follows them.
- **Developer-adjacent company** → they value technical depth and developer empathy.
- **Scaling fast** → they need someone comfortable with ambiguity and "build while flying."
- **Enterprise focus** → they need calm, composure, and executive communication.

#### 2E. Structure the Prep Output

The prep should always include these sections. Tailor detail to available time.

**1. Meeting Context (top of output)**
```
## Meeting Context

- **Who**: [Name], [Title]
- **When**: [Day], [Time] ET
- **Length**: [X] minutes
- **Stage**: Hiring manager screen / Technical / Behavioral / Panel
```

**2. Who You're Talking To**
A 3-4 paragraph profile of the interviewer that connects their background to what
they'll care about. Example:

> "Sunil has built customer success orgs at Stack Overflow (developer community) and
> HockeyStack (B2B SaaS). He's a CMU grad with a CS-adjacent background — he'll respect
> technical depth. He's now at OpenRouter, which grew from $10M to $50M ARR in 6 months.
> He's not here to manage a BAU team — he's building an organization during hypergrowth."

**3. Where the Company Is Right Now**
Key company context that informs the conversation. 3-5 bullet points of the most
impactful facts (funding, revenue, recent news, product launches).

**4. Talking Points (Prioritized)**
Ordered by importance for the time budget. Each talking point should:

- Start with a **quote-ready sentence** the user can say verbatim
- Connect their **specific experience** to what the interviewer needs
- Cite **evidence from their own materials** (resume bullets, study guide insights,
  take-home lessons)
- Flag any **gaps to address** with bridging language

Format:
```
### 1. [Theme/Requirement]

**Your angle:**
"[1-2 sentence interview-ready narrative]"

**Why this matters to [Interviewer Name]:**
[Connection to the interviewer's context — what they're building, what they care about]

**Evidence you can draw on:**
- [Quote from user's resume or materials]
- [Quote from user's prep notes]

**Gap to address (if any):**
[Honest bridging language]
```

**5. Questions to Ask**
2-3 questions tailored to the interviewer's role, stage of company, and what they're
building. Avoid generic "what's the culture like?" questions. Time-box recommendations.

**6. Time Budget**
Map the available minutes to what to cover:

```
| Phase | Time | What |
|-------|------|------|
| Open  | 2 min | Warm intro, why you're excited |
| You talk | 8-10 min | Hit 2-3 talking points (let them steer) |
| Questions | 5 min | 1-2 sharp questions |
| Close | 2-3 min | Strong closing signal |
```

**7. Posture & Tone**
1-3 specific reminders about how to come across to THIS interviewer:

- "Sunil is a builder. Frame yourself as someone who constructs, not just executes."
- "He's technical enough to know when you're hand-waving. Be precise."
- "The company is growing 5x/year. Comfort with ambiguity is a feature, not a bug."

### Phase 3: Optional Deep Drills

After the main prep, offer to:

- **Mock interview**: "Want me to roleplay as [Interviewer Name] and fire questions at you?"
- **STAR story prep**: Suggest 2-3 behavioral stories to have ready based on the JD
- **Technical scenario walkthrough**: If the meeting might include a troubleshooting discussion,
  prep 1-2 frameworks (e.g., "How I'd debug a 503 at an API routing layer")

## Pitfalls

- **Don't guess**. If company or interviewer info is scarce, say so. Surface what you
  did find and flag uncertainty rather than fabricating. For small startups (~8-15 people),
  recent hires may not have a discoverable LinkedIn profile — acknowledge this and focus
  on what the interview type (technical, ops, behavioral) tells you about what to expect.
- **Don't overwrite.** If the user has their own prep notes, integrate them — don't
  ignore them and write from scratch. It wastes their preparation effort and misses
  signals about what they want to emphasize.
- **Don't skip the time budget.** A 20-minute meeting needs different advice than a
  60-minute panel. Be explicit about what to prioritize when time is tight.
- **Don't assume stage.** Verify whether the company is early-stage, growth-stage, or
  late-stage. The advice changes dramatically.
- **Don't hallucinate interview questions.** If you generate mock questions, label them
  clearly as "typical for this type of role" — not "these are the questions they'll ask."
- **Don't repeat questions across interviewers.** In multi-interview sessions, each
  interviewer should get unique questions. Repeating "what's the first 90 days look like?"
  to two people in the same block looks lazy.
- **Don't save the prep to a generic path.** Save to the user's Obsidian vault under
  `~/Documents/Obsidian Vault/Jobs/{Company}/` with a descriptive filename including
  the date and interview type (e.g., "May 11 Interview Prep - Technical + Ops.md").

## Example Trigger

> User: "I have a 20-minute meeting with Sunil Joseph (VP of CS & Support) at OpenRouter
> on Wednesday. Help me prep."

Triggers research of OpenRouter ($1.3B valuation, $50M ARR, hypergrowth), Sunil's background
(CMU, Stack Overflow, HockeyStack), discovers user's existing study guide and resume-to-JD
mapping in Obsidian, and synthesizes a 20-minute strategy with prioritized talking points.

## Related Skills

- `tailored-resume-generator` — for static resume-to-JD mapping and document optimization.
  This skill is complementary: use `tailored-resume-generator` when the user needs a
  document, and `hiring-manager-prep` when they need conversation strategy.
