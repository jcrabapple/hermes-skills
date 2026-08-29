#!/usr/bin/env python3
"""
triage.py — Symptom red flag screening and triage verdict builder.

Use this when the user reports symptoms. It:
  1. Walks through acute + chronic red flags (interactive) or accepts
     pre-collected answers (--flags)
  2. Determines urgency level (EMERGENCY / URGENT / SOON / ROUTINE / SELF-CARE)
  3. Outputs a structured triage verdict the agent can paste into chat

This script does NOT diagnose. It only:
  - Screens for red flag patterns that warrant emergency care
  - Determines an action level
  - Generates a scaffold for the agent's differential response

Usage:
  Interactive:    python3 triage.py
  Pre-collected:  python3 triage.py --flags "chest_pain:radiating_to_arm,severe_headache:thunderclap"
  Test mode:      python3 triage.py --demo

Output goes to stdout in a copy-pasteable format.
"""
import argparse
import json
import sys
from dataclasses import dataclass, field
from typing import Optional


# Red flag patterns. Each entry: (id, label, question, action_level_if_yes)
# action_level_if_yes is the minimum urgency triggered by this single flag.
ACUTE_FLAGS = [
    ("chest_pain_crushing", "Crushing/tight chest pain (or radiating to arm/jaw/neck)",
     "EMERGENCY"),
    ("thunderclap_headache", "Sudden severe 'worst ever' headache",
     "EMERGENCY"),
    ("stroke_symptoms", "Stroke symptoms (face droop, arm weakness, slurred speech)",
     "EMERGENCY"),
    ("severe_abdominal", "Severe abdominal pain, especially rigid or with fever",
     "EMERGENCY"),
    ("severe_breathing", "Severe shortness of breath (can't speak, blue lips)",
     "EMERGENCY"),
    ("high_fever_neuro", "High fever with stiff neck, confusion, or rash",
     "EMERGENCY"),
    ("severe_bleeding", "Severe bleeding or major trauma",
     "EMERGENCY"),
    ("loss_of_consciousness", "Loss of consciousness or seizure",
     "EMERGENCY"),
    ("anaphylaxis", "Severe allergic reaction (face/throat swelling, can't breathe)",
     "EMERGENCY"),
    ("vision_loss", "Sudden vision loss or severe eye pain",
     "EMERGENCY"),
    ("suicidal_ideation", "Thoughts of suicide or self-harm",
     "EMERGENCY"),
    ("persistent_vomiting", "Persistent vomiting (can't keep fluids down 24h+)",
     "URGENT"),
]

CHRONIC_FLAGS = [
    ("weight_loss", "Unexplained weight loss", "SOON"),
    ("blood_urine", "Blood in urine", "SOON"),
    ("blood_stool", "Blood in stool or black/tarry stool", "SOON"),
    ("postmenopausal_bleeding", "Vaginal bleeding after menopause", "SOON"),
    ("back_pain_neuro", "Back pain with numbness, weakness, or bowel/bladder issues",
     "EMERGENCY"),
    ("cough_blood", "Coughing blood", "URGENT"),
    ("persistent_cough", "Cough lasting more than 3 weeks", "SOON"),
    ("persistent_fatigue", "Fatigue lasting more than 2 weeks without clear cause",
     "SOON"),
    ("night_sweats", "Drenching night sweats", "SOON"),
    ("new_lump", "New lump or mass lasting more than 2 weeks", "SOON"),
    ("bowel_change", "Persistent change in bowel or bladder habits (>2 weeks)",
     "SOON"),
    ("nonhealing_lesion", "Skin lesion that won't heal or is changing", "SOON"),
    ("hoarseness", "Hoarseness or trouble swallowing lasting >2 weeks", "SOON"),
    ("swollen_ankles_sob", "Swollen ankles WITH shortness of breath",
     "URGENT"),
]

# Action levels in priority order (highest first)
ACTION_PRIORITY = ["EMERGENCY", "URGENT", "SOON", "ROUTINE", "SELF_CARE"]

ACTION_LABEL = {
    "EMERGENCY": ("🟥 EMERGENCY", "Call 911 (US) / 999 (UK) / your local emergency number now, "
                                    "or have someone drive you to the nearest ER. "
                                    "Do not drive yourself. Do not delay."),
    "URGENT": ("🟧 URGENT", "Same-day evaluation needed. Call your GP now for an "
                             "urgent slot, or go to urgent care. If you can't reach "
                             "either within hours, go to the ER."),
    "SOON": ("🟨 SOON", "Call your GP / primary care first thing tomorrow and ask "
                        "for an urgent appointment within 48–72 hours. Mention "
                        "the specific red flag so they can prioritize."),
    "ROUTINE": ("🟩 ROUTINE", "Schedule an appointment in the coming weeks. "
                              "Watch for any new red flags that would escalate you."),
    "SELF_CARE": ("🟦 SELF-CARE", "Manage at home with monitoring. See a clinician "
                                  "if symptoms worsen, new red flags appear, or no "
                                  "improvement in 1–2 weeks."),
}


@dataclass
class TriageResult:
    present_flags: list = field(default_factory=list)
    escalation: Optional[str] = None
    notes: list = field(default_factory=list)

    def add_flag(self, flag_id: str, label: str, action: str):
        self.present_flags.append({
            "id": flag_id,
            "label": label,
            "action": action,
        })
        if self.escalation is None or ACTION_PRIORITY.index(action) < ACTION_PRIORITY.index(self.escalation):
            self.escalation = action

    def render(self) -> str:
        out = []
        out.append("=" * 70)
        out.append("TRIAGE SCREENING RESULT")
        out.append("=" * 70)

        if not self.present_flags:
            out.append("\n✅ No red flags identified in your answers.\n")
            out.append("⚠️  This does NOT mean everything is fine. It means none of the")
            out.append("   specific emergency patterns we screened for were present.")
            out.append("   If you have any concern, see a clinician.\n")
        else:
            out.append(f"\n⚠️  Red flags identified: {len(self.present_flags)}\n")
            for f in self.present_flags:
                out.append(f"  • {f['label']}  →  {f['action']}")
            out.append("")

        if self.escalation:
            label, action_text = ACTION_LABEL[self.escalation]
            out.append("─" * 70)
            out.append(f"RECOMMENDED ACTION: {label}")
            out.append("─" * 70)
            out.append(action_text)
            out.append("")

        out.append("─" * 70)
        out.append("NEXT STEP FOR AGENT: build a differential diagnosis")
        out.append("─" * 70)
        out.append("Use references/differential-dx.md to generate a 3–5 item")
        out.append("differential based on the user's symptoms. Present it with")
        out.append("the standard disclaimer (see SKILL.md).")
        out.append("")
        if self.present_flags:
            out.append("Flag data (JSON, for downstream processing):")
            out.append(json.dumps([f for f in self.present_flags], indent=2))

        return "\n".join(out)


def parse_flags(flag_string: str) -> dict:
    """Parse a comma-separated flag string like 'chest_pain_crushing,thunderclap_headache'."""
    if not flag_string:
        return {}
    return {f.strip(): True for f in flag_string.split(",") if f.strip()}


def screen_flags(present: dict) -> TriageResult:
    """Given a dict of flag_id -> True, produce a TriageResult."""
    result = TriageResult()
    all_flags = ACUTE_FLAGS + CHRONIC_FLAGS
    for flag_id, label, action in all_flags:
        if present.get(flag_id):
            result.add_flag(flag_id, label, action)
    return result


def run_interactive() -> int:
    """Walk through red flag questions interactively."""
    print("=" * 70)
    print("RED FLAG SCREENING")
    print("=" * 70)
    print("\nAnswer yes/no to each. This screens for emergency patterns.")
    print("Type 'q' to quit.\n")

    present = {}
    all_flags = ACUTE_FLAGS + CHRONIC_FLAGS

    for i, (flag_id, label, action) in enumerate(all_flags, 1):
        section = "ACUTE" if (flag_id, label, action) in ACUTE_FLAGS else "CHRONIC"
        # Show section header
        if i == 1 or (i == len(ACUTE_FLAGS) + 1):
            print(f"\n{'─' * 70}")
            print(f"  {section} RED FLAGS")
            print(f"{'─' * 70}")

        answer = input(f"\n[{i}/{len(all_flags)}] {label}  (y/n): ").strip().lower()
        if answer in ("q", "quit", "exit"):
            print("\nExiting.")
            return 1
        if answer in ("y", "yes"):
            present[flag_id] = True

    result = screen_flags(present)
    print("\n" + result.render())
    return 0


def run_demo() -> int:
    """Demo: chest pain scenario."""
    print("[demo mode] Pretending user reports crushing chest pain radiating to arm.\n")
    present = {"chest_pain_crushing": True}
    result = screen_flags(present)
    print(result.render())
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Screen for medical red flags and produce a triage verdict."
    )
    parser.add_argument(
        "--flags",
        help="Comma-separated flag IDs that are present. "
             "Use --list-flags to see available IDs.",
    )
    parser.add_argument(
        "--list-flags",
        action="store_true",
        help="Print all available red flag IDs and exit.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run a demo scenario.",
    )

    args = parser.parse_args()

    if args.list_flags:
        print("\nAvailable red flag IDs:\n")
        print("ACUTE (EMERGENCY-level urgency):")
        for flag_id, label, action in ACUTE_FLAGS:
            print(f"  {flag_id:<28} → {action}")
        print("\nCHRONIC (URGENT to SOON):")
        for flag_id, label, action in CHRONIC_FLAGS:
            print(f"  {flag_id:<28} → {action}")
        return 0

    if args.demo:
        return run_demo()

    if args.flags is not None:
        # --flags was passed (including empty string) — non-interactive mode
        present = parse_flags(args.flags)
        result = screen_flags(present)
        print(result.render())
        return 0

    # Default: interactive
    return run_interactive()


if __name__ == "__main__":
    sys.exit(main())
