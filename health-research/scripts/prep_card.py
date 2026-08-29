#!/usr/bin/env python3
"""
prep_card.py — Generate a doctor visit prep card from structured input.

Takes a Python dict (or JSON file) describing the visit and outputs a
formatted markdown card the user can print, screenshot, or paste into
their phone.

Usage:
  From JSON file:  python3 prep_card.py visit.json
  Interactive:    python3 prep_card.py --interactive
  Demo:           python3 prep_card.py --demo

JSON schema (all fields optional except visit_type and reason):
{
  "visit_type": "new_problem" | "follow_up" | "med_review" | "test_results" | "surgery",
  "visit_date": "2026-07-15",
  "doctor": "Dr. Smith",
  "reason": "Sharp chest pain when exercising, 2 weeks",
  "symptoms": [
    {
      "name": "Sharp chest pain",
      "onset": "2 weeks ago",
      "severity": "7/10 at worst",
      "pattern": "Only with exertion, lasts 5 min, goes away with rest",
      "better_with": "Rest",
      "worse_with": "Climbing stairs, stress"
    }
  ],
  "medications": [
    {"name": "Lisinopril", "dose": "10mg", "frequency": "daily"}
  ],
  "allergies": [
    {"substance": "Penicillin", "reaction": "rash"}
  ],
  "labs_completed": [
    {"test": "Iron panel", "result": "Normal", "date": "2026-05"}
  ],
  "labs_pending": [
    {"test": "Vitamin B12", "reason": "Status unknown — confirm if tested"},
    {"test": "TSH", "reason": "Status unknown — fatigue workup"}
  ],
  "history": {
    "conditions": ["Hypertension", "Type 2 diabetes"],
    "surgeries": ["Appendectomy 2010"],
    "family": ["Father: heart attack at 55"]
  },
  "tried_so_far": "Tried OTC antacids, no help",
  "worried_it_might_be": "Heart attack risk",
  "questions": [
    "What could be causing this chest pain?",
    "Do I need a stress test?"
  ],
  "what_i_want": "Clearer diagnosis and treatment plan"
}

Visit-type question banks are auto-appended if questions field is empty.
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


# Default question banks by visit type. Add 3-5 of these if the user didn't supply.
QUESTION_BANKS = {
    "new_problem": [
        "What could be causing this? What are the most likely causes?",
        "Do I need any tests? If so, what are they looking for?",
        "What happens if I wait and see?",
        "How long should I expect this to last?",
        "What can I do at home to feel better?",
        "What symptoms should send me back sooner?",
    ],
    "follow_up": [
        "How will we know if the treatment is working?",
        "Are the side effects I'm experiencing normal?",
        "Do I need any changes to my treatment plan?",
        "What should I track or measure between now and the next visit?",
        "What would tell us this treatment isn't working?",
    ],
    "med_review": [
        "Why am I on this medication? What does it do?",
        "Are there side effects I should watch for?",
        "Does it interact with my other medications, supplements, or herbs?",
        "Could we lower the dose or try something else?",
        "Is there a cheaper alternative?",
        "What if I want to stop taking it?",
    ],
    "test_results": [
        "What do these results mean in plain language?",
        "How concerning are these results?",
        "Do I need more tests?",
        "What changes (if any) do I need to make?",
        "When should we re-test?",
    ],
    "surgery": [
        "Why do I need this surgery? What happens if I don't have it?",
        "Are there non-surgical options?",
        "What are the risks, and how often do they happen?",
        "How many of these have you done? What's your success rate?",
        "What does recovery look like — how long, what can/can't I do?",
        "Will I need help at home? For how long?",
    ],
}

VISIT_TYPE_LABEL = {
    "new_problem": "New problem / new symptom",
    "follow_up": "Follow-up",
    "med_review": "Medication review",
    "test_results": "Test results discussion",
    "surgery": "Surgery decision",
}


def format_med(med: dict) -> str:
    """Format a medication entry."""
    name = med.get("name", "?")
    dose = med.get("dose", "")
    freq = med.get("frequency", "")
    parts = [name]
    if dose:
        parts.append(dose)
    if freq:
        parts.append(freq)
    return " • ".join(parts)


def format_symptom(s: dict, idx: int) -> str:
    """Format a symptom entry."""
    lines = [f"{idx}. **{s.get('name', 'Symptom')}**"]
    if s.get("onset"):
        lines.append(f"   - Started: {s['onset']}")
    if s.get("severity"):
        lines.append(f"   - Severity: {s['severity']}")
    if s.get("pattern"):
        lines.append(f"   - Pattern: {s['pattern']}")
    if s.get("better_with"):
        lines.append(f"   - Better with: {s['better_with']}")
    if s.get("worse_with"):
        lines.append(f"   - Worse with: {s['worse_with']}")
    return "\n".join(lines)


def format_lab_done(lab: dict) -> str:
    """Format a completed lab entry."""
    test = lab.get("test", "?")
    result = lab.get("result", "")
    date = lab.get("date", "")
    line = f"  • {test}"
    if result:
        line += f"  →  {result}"
    if date:
        line += f"  ({date})"
    return line


def format_lab_pending(lab: dict) -> str:
    """Format a pending / status-unknown lab entry."""
    test = lab.get("test", "?")
    reason = lab.get("reason", "Status unknown")
    indication = lab.get("indication", "")
    line = f"  • {test}  →  {reason}"
    if indication:
        line += f"  [{indication}]"
    return line


def render_card(data: dict) -> str:
    """Render a prep card from structured data."""
    visit_type = data.get("visit_type", "new_problem")
    type_label = VISIT_TYPE_LABEL.get(visit_type, visit_type)

    out = []
    out.append("=" * 70)
    out.append(f"DOCTOR VISIT PREP CARD — {type_label.upper()}")
    out.append("=" * 70)

    # Visit details
    out.append("\n📅 VISIT DETAILS")
    out.append("─" * 70)
    out.append(f"  Date:    {data.get('visit_date', '________________')}")
    out.append(f"  Doctor:  {data.get('doctor', '________________')}")
    out.append(f"  Reason:  {data.get('reason', '________________')}")

    # Symptoms
    symptoms = data.get("symptoms", [])
    if symptoms:
        out.append(f"\n🤒 MY SYMPTOMS ({len(symptoms)})")
        out.append("─" * 70)
        for i, s in enumerate(symptoms, 1):
            out.append(format_symptom(s, i))
            out.append("")

    # Medications
    meds = data.get("medications", [])
    if meds:
        out.append(f"\n💊 MY CURRENT MEDICATIONS ({len(meds)})")
        out.append("─" * 70)
        out.append("  (Bring the bottles if you can)")
        for m in meds:
            out.append(f"  • {format_med(m)}")

    # Allergies
    allergies = data.get("allergies", [])
    if allergies:
        out.append(f"\n⚠️  ALLERGIES ({len(allergies)})")
        out.append("─" * 70)
        for a in allergies:
            sub = a.get("substance", "?")
            rxn = a.get("reaction", "")
            line = f"  • {sub}"
            if rxn:
                line += f"  →  {rxn}"
            out.append(line)

    # Labs completed
    labs_done = data.get("labs_completed", [])
    if labs_done:
        out.append(f"\n🧪 LABS ALREADY COMPLETED ({len(labs_done)})")
        out.append("─" * 70)
        out.append("  (Bring copies of the reports if you have them)")
        for lab in labs_done:
            out.append(format_lab_done(lab))

    # Labs pending or status unknown
    labs_pending = data.get("labs_pending", [])
    if labs_pending:
        out.append(f"\n🔬 LABS PENDING OR STATUS UNKNOWN ({len(labs_pending)})")
        out.append("─" * 70)
        out.append("  (Confirm with the doctor — these may already have been done)")
        for lab in labs_pending:
            out.append(format_lab_pending(lab))

    # History
    history = data.get("history", {})
    if any(history.values()):
        out.append("\n📋 RELEVANT HISTORY")
        out.append("─" * 70)
        if history.get("conditions"):
            conditions = history["conditions"]
            if isinstance(conditions, list):
                out.append(f"  Conditions: {', '.join(conditions)}")
            else:
                out.append(f"  Conditions: {conditions}")
        if history.get("surgeries"):
            surgeries = history["surgeries"]
            if isinstance(surgeries, list):
                out.append(f"  Surgeries:  {', '.join(surgeries)}")
            else:
                out.append(f"  Surgeries:  {surgeries}")
        if history.get("family"):
            family = history["family"]
            # Accept either a list (join with commas) or a string (use as-is)
            if isinstance(family, list):
                out.append(f"  Family:     {', '.join(family)}")
            else:
                out.append(f"  Family:     {family}")

    # What I've tried
    if data.get("tried_so_far"):
        out.append("\n🧪 WHAT I'VE ALREADY TRIED")
        out.append("─" * 70)
        out.append(f"  {data['tried_so_far']}")

    # What I'm worried about
    if data.get("worried_it_might_be"):
        out.append("\n💭 WHAT I'M WORRIED IT MIGHT BE")
        out.append("─" * 70)
        out.append(f"  {data['worried_it_might_be']}")

    # Questions
    questions = data.get("questions", [])
    if not questions:
        # Auto-populate from visit type bank
        questions = QUESTION_BANKS.get(visit_type, [])[:5]
        out.append(f"\n❓ QUESTIONS TO ASK (auto-suggested for {type_label})")
    else:
        out.append(f"\n❓ MY TOP QUESTIONS ({len(questions)})")
    out.append("─" * 70)
    for i, q in enumerate(questions, 1):
        out.append(f"  {i}. {q}")

    # What I want from this visit
    if data.get("what_i_want"):
        out.append("\n🎯 WHAT I WANT FROM THIS VISIT")
        out.append("─" * 70)
        out.append(f"  {data['what_i_want']}")

    # Notes section
    out.append("\n📝 NOTES DURING THE VISIT")
    out.append("─" * 70)
    out.append("  What the doctor said:")
    out.append("  _____________________________________________________________")
    out.append("  _____________________________________________________________")
    out.append("")
    out.append("  Next steps:")
    out.append("  _____________________________________________________________")
    out.append("  _____________________________________________________________")
    out.append("")
    out.append("  Follow-up date: ______________")

    # Footer
    out.append("\n" + "─" * 70)
    out.append("REMEMBER TO BRING:")
    out.append("  • Photo ID + insurance card")
    out.append("  • Medication bottles (or full list with doses)")
    out.append("  • A trusted person if possible (helps with remembering details)")
    out.append("  • Something to take notes on, or ask to record the visit")
    out.append("─" * 70)

    return "\n".join(out)


def run_interactive() -> int:
    """Walk through prep card fields interactively."""
    print("=" * 70)
    print("DOCTOR VISIT PREP CARD — Interactive builder")
    print("=" * 70)
    print("\nAnswer each prompt. Press Enter to skip optional fields.\n")

    data = {}

    # Visit type
    print("Visit types:")
    for k, v in VISIT_TYPE_LABEL.items():
        print(f"  {k}: {v}")
    visit_type = input("\nVisit type (new_problem/follow_up/med_review/test_results/surgery): ").strip()
    data["visit_type"] = visit_type if visit_type in VISIT_TYPE_LABEL else "new_problem"

    data["visit_date"] = input("Visit date (YYYY-MM-DD, or leave blank): ").strip()
    data["doctor"] = input("Doctor name (or leave blank): ").strip()
    data["reason"] = input("Reason for visit (one line): ").strip()

    # Symptoms (loop)
    print("\n--- SYMPTOMS (optional) ---")
    print("Add symptoms. Type 'done' when finished.")
    data["symptoms"] = []
    while True:
        print(f"\nSymptom #{len(data['symptoms']) + 1}:")
        name = input("  Name (or 'done'): ").strip()
        if name.lower() in ("done", "", "skip"):
            break
        s = {"name": name}
        s["onset"] = input("  Onset (e.g., '2 weeks ago'): ").strip()
        s["severity"] = input("  Severity (e.g., '7/10'): ").strip()
        s["pattern"] = input("  Pattern (e.g., 'only at night'): ").strip()
        s["better_with"] = input("  Better with: ").strip()
        s["worse_with"] = input("  Worse with: ").strip()
        data["symptoms"].append(s)

    # Medications (loop)
    print("\n--- MEDICATIONS (optional) ---")
    print("Add medications. Type 'done' when finished.")
    data["medications"] = []
    while True:
        print(f"\nMedication #{len(data['medications']) + 1}:")
        name = input("  Name (or 'done'): ").strip()
        if name.lower() in ("done", "", "skip"):
            break
        m = {"name": name, "dose": input("  Dose: ").strip(),
             "frequency": input("  Frequency (e.g., 'daily', 'twice a day'): ").strip()}
        data["medications"].append(m)

    data["tried_so_far"] = input("\nWhat have you already tried? ").strip()
    data["worried_it_might_be"] = input("What are you worried it might be? ").strip()

    print("\n--- YOUR QUESTIONS ---")
    print(f"(Leave blank to use the suggested questions for {VISIT_TYPE_LABEL[data['visit_type']]})")
    use_suggested = input("Use suggested questions? (y/n): ").strip().lower()
    if use_suggested != "y":
        data["questions"] = []
        while True:
            q = input(f"  Question #{len(data['questions']) + 1} (or 'done'): ").strip()
            if q.lower() in ("done", ""):
                break
            data["questions"].append(q)
    else:
        data["questions"] = []

    print("\n" + render_card(data))
    return 0


def run_demo() -> int:
    """Demo: chest pain scenario."""
    demo_data = {
        "visit_type": "new_problem",
        "visit_date": datetime.now().strftime("%Y-%m-%d"),
        "doctor": "Dr. Smith (primary care)",
        "reason": "Sharp chest pain when exercising, 2 weeks",
        "symptoms": [
            {
                "name": "Sharp chest pain",
                "onset": "2 weeks ago, after climbing stairs",
                "severity": "7/10 at worst",
                "pattern": "Only with exertion, lasts 2–5 min, goes away with rest",
                "better_with": "Rest, sitting down",
                "worse_with": "Climbing stairs, stress, big meals",
            },
            {
                "name": "Occasional shortness of breath",
                "onset": "Same time as chest pain",
                "severity": "5/10",
                "pattern": "With the chest pain episodes",
                "better_with": "Rest",
                "worse_with": "Same as chest pain",
            },
        ],
        "medications": [
            {"name": "Lisinopril", "dose": "10mg", "frequency": "daily"},
            {"name": "Metformin", "dose": "500mg", "frequency": "twice daily"},
            {"name": "Aspirin", "dose": "81mg", "frequency": "daily"},
        ],
        "allergies": [
            {"substance": "Penicillin", "reaction": "rash"},
        ],
        "history": {
            "conditions": ["Hypertension", "Type 2 diabetes"],
            "surgeries": ["Appendectomy 2010"],
            "family": ["Father: heart attack at 55", "Mother: type 2 diabetes"],
        },
        "tried_so_far": "Tried OTC antacids (Tums) — no help",
        "worried_it_might_be": "Heart attack risk / coronary artery disease",
        "questions": [],
        "what_i_want": "Clearer diagnosis, treatment plan, and whether I need a cardiologist",
    }
    print("[demo mode] Generating prep card for chest pain scenario.\n")
    print(render_card(demo_data))
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Generate a doctor visit prep card."
    )
    parser.add_argument(
        "json_file",
        nargs="?",
        help="Path to a JSON file with the visit data (see script header for schema).",
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Walk through fields interactively.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run a demo scenario.",
    )

    args = parser.parse_args()

    if args.demo:
        return run_demo()

    if args.interactive:
        return run_interactive()

    if args.json_file:
        path = Path(args.json_file)
        if not path.exists():
            print(f"Error: file not found: {args.json_file}", file=sys.stderr)
            return 1
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON: {e}", file=sys.stderr)
            return 1
        print(render_card(data))
        return 0

    # No args — show help
    parser.print_help()
    print("\n\nOr run with --demo to see an example.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
