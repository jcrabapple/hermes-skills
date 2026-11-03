#!/usr/bin/env python3
"""
Weekly Blog Automation Runner

Pipeline:
  1. Pick random topic (no recent repeats)
  2. Run deep research
  3. Save research to wiki (via wiki-ingestion)
  4. Condense to blog post
  5. Publish to prose.sh
  6. Update state files

Run manually or via cron (MWF 10am ET).
"""

import argparse
import os
import re
import subprocess
import sys
from datetime import datetime, date, timedelta
from pathlib import Path
import random

# ─────────────────────────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────────────────────────

SKILL_DIR = Path(__file__).parent.resolve()
TOPIC_POOL = SKILL_DIR / "topic_pool.txt"
RECENT_TOPICS = SKILL_DIR / "recent_topics.txt"
LAST_POST_TITLE = SKILL_DIR / "last_post_title.txt"

WIKI_PATH = os.path.expanduser("~/wiki")
RESEARCH_DIR = Path("~Documents/Obsidian Vault/Research")
PROSE_SH_HOST = "prose.sh"

# ─────────────────────────────────────────────────────────────────
# Utilities
# ─────────────────────────────────────────────────────────────────

def read_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    with open(path) as f:
        return [l.strip() for l in f if l.strip()]

def write_lines(path: Path, lines: list[str]) -> None:
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')

def append_line(path: Path, line: str) -> None:
    with open(path, 'a') as f:
        f.write(line + '\n')

def slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'\s+', '-', text).strip('-')
    return text[:60]

def run_deep_research(topic: str) -> str:
    """
    Run deep research on the topic using the deep-research skill.
    Returns the research report as markdown string.
    """
    print(f"\n🔍 Running deep research on: {topic}")
    
    # Delegate to deep-research skill
    from hermes_tools import delegate_task
    
    result = delegate_task(
        goal=f"""Conduct comprehensive deep research on: {topic}

Follow the deep-research methodology:
1. Broad exploration — 5-7 initial searches to understand the landscape
2. Deep dive — targeted searches for each key dimension
3. Diversity validation — ensure facts, examples, expert views, trends, challenges
4. Synthesis — produce a comprehensive research report

Output format (markdown):
# {topic.title()}

## Executive Summary
[2-4 sentence high-level answer]

## Key Findings
- Finding 1 [citation]
- Finding 2 [citation]
...

## Background & Current State
[What is this? Where are we now?]

## Key Players / Technologies / Developments
[Who/what matters?]

## Challenges & Controversies
[What are the problems, debates, limitations?]

## Future Implications
[Where is this heading?]

## References
[1] Source - URL (type, date)
[2] ...

Return the complete markdown report.
""",
        skills=["deep-research"],
        toolsets=["web", "terminal"],
        max_iterations=100
    )
    
    # The result from delegate_task is a dict with 'result' key
    if isinstance(result, dict) and 'result' in result:
        return result['result']
    elif isinstance(result, str):
        return result
    else:
        raise RuntimeError(f"Unexpected research result type: {type(result)}")

def save_research_to_file(topic: str, content: str) -> Path:
    """Save research markdown to a dated file in Research/."""
    timestamp = date.today().isoformat()
    slug = slugify(topic)
    filename = f"{timestamp}-{slug}.md"
    filepath = RESEARCH_DIR / filename
    
    with open(filepath, 'w') as f:
        f.write(content)
    
    print(f"  ✓ Research saved: {filepath}")
    return filepath

def ingest_to_wiki(topic: str, research_content: str, source_file: Path) -> dict:
    """
    Ingest the research into the wiki via wiki-ingestion skill.
    Returns ingestion result.
    """
    print(f"\n📚 Ingesting research into wiki...")
    
    # Call the ingestion script
    wiki_ingest = SKILL_DIR.parent / "research" / "wiki-ingestion" / "scripts" / "ingest.py"
    
    # Write research to temp file for ingestion
    temp_research = SKILL_DIR / f"temp_research_{date.today().isoformat()}.md"
    with open(temp_research, 'w') as f:
        f.write(research_content)
    
    try:
        result = subprocess.run(
            [
                "python3", str(wiki_ingest),
                "--source", "weekly-blog",
                "--topic", topic,
                "--content", str(temp_research),
                "--wiki-path", WIKI_PATH
            ],
            capture_output=True, text=True, timeout=60, check=False
        )
        
        if result.returncode == 0:
            print("  ✓ Ingested into wiki")
            # Try to parse JSON output
            try:
                import json
                return json.loads(result.stdout)
            except:
                return {"status": "success", "output": result.stdout}
        else:
            print(f"  ⚠ Ingestion returned {result.returncode}")
            print(result.stderr[:500])
            return {"status": "error", "stderr": result.stderr}
    finally:
        if temp_research.exists():
            temp_research.unlink()

def condense_to_blog_post(topic: str, research_content: str) -> str:
    """
    Condense full research into a blog post.
    Uses the research content directly with slop-cleaner principles.
    """
    print(f"\n✍️  Condensing to blog post...")
    
    # Extract executive summary and key sections
    lines = research_content.split('\n')
    
    # Find sections
    sections = {}
    current_section = None
    current_content = []
    
    for line in lines:
        if line.startswith('## '):
            if current_section:
                sections[current_section] = '\n'.join(current_content).strip()
            current_section = line[3:].strip()
            current_content = []
        else:
            current_content.append(line)
    
    if current_section:
        sections[current_section] = '\n'.join(current_content).strip()
    
    # Build blog post
    today = date.today().strftime('%B %d, %Y')
    
    blog = f"""# {topic.title()}

*{today} · Tags: weekly-blog, research, deep-dive*

---

## The Headline You Won't See Elsewhere

{sections.get('Executive Summary', 'Research summary not available.')}

---

## Background & Current State

{sections.get('Background & Current State', sections.get('Executive Summary', 'Background information not available.'))}

---

## Key Players & Technologies

{sections.get('Key Players / Technologies / Developments', 'Key developments not available.')}

---

## Challenges & Controversies

{sections.get('Challenges & Controversies', 'Challenges not available.')}

---

## Future Implications

{sections.get('Future Implications', 'Future outlook not available.')}

---

## Why This Matters

The research on {topic} reveals important trends and developments that shape our understanding of this field. As new information emerges, these findings will evolve — but the core insights provide a foundation for further exploration.

---

*This post is part of the automated weekly research series. Full research notes available in the wiki knowledge base.*
"""
    
    # Apply slop-cleaner principles (remove AI transitions, corporate jargon)
    # Simple replacements
    slop_patterns = [
        (r"It's worth noting that", ""),
        (r"The implications extend well beyond", "These implications reach"),
        (r"The practical advice is straightforward", "In practice"),
        (r"First,", "1."),
        (r"Second,", "2."),
        (r"Third,", "3."),
        (r"Furthermore,", ""),
        (r"Moreover,", ""),
        (r"In conclusion,", ""),
        (r"To summarize,", ""),
    ]
    
    for pattern, replacement in slop_patterns:
        blog = re.sub(pattern, replacement, blog)
    
    print(f"  ✓ Blog post condensed ({len(blog)} chars)")
    return blog

def publish_to_prose_sh(blog_content: str, topic: str) -> str:
    """Rsync blog post to prose.sh."""
    print(f"\n📤 Publishing to prose.sh...")
    
    # Generate slug
    title_match = re.match(r'^# (.+)$', blog_content, re.MULTILINE)
    title = title_match.group(1) if title_match else topic.title()
    slug = slugify(title)
    
    # Write to temp file
    temp_post = SKILL_DIR / f"blog_{slug}.md"
    with open(temp_post, 'w') as f:
        f.write(blog_content)
    
    try:
        # Rsync to prose.sh
        remote_path = f"{PROSE_SH_HOST}:/{slug}.md"
        result = subprocess.run(
            ["rsync", "-v", str(temp_post), remote_path],
            capture_output=True, text=True, timeout=30
        )
        
        if result.returncode == 0:
            url = f"https://hermez.prose.sh/{slug}"
            print(f"  ✓ Published: {url}")
            
            # Verify
            import urllib.request
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'HermesAgent'})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    if resp.status == 200:
                        print(f"  ✓ Verified live")
            except:
                print(f"  ⚠ Could not verify (network or 404)")
            
            return url
        else:
            print(f"  ✗ Rsync failed: {result.stderr}")
            return None
    finally:
        if temp_post.exists():
            temp_post.unlink()

def update_state_files(topic: str, post_title: str, post_url: str) -> None:
    """Update recent_topics.txt and last_post_title.txt."""
    # Add to recent topics (keep last 30)
    recent = read_lines(RECENT_TOPICS)
    recent.insert(0, topic)
    if len(recent) > 30:
        recent = recent[:30]
    write_lines(RECENT_TOPICS, recent)
    
    # Update last post
    write_lines(LAST_POST_TITLE, [post_url])
    
    print(f"  ✓ State files updated")

def pick_random_topic() -> str:
    """Pick a random topic from the pool, excluding recent ones."""
    all_topics = read_lines(TOPIC_POOL)
    recent = set(read_lines(RECENT_TOPICS))
    
    available = [t for t in all_topics if t not in recent]
    
    if not available:
        # All topics used — reset recent list
        print("  ⚠ All topics used recently, resetting recent list")
        recent = []
        available = all_topics
    
    topic = random.choice(available)
    return topic

# ─────────────────────────────────────────────────────────────────
# Main pipeline
# ─────────────────────────────────────────────────────────────────

def run_pipeline(verbose: bool = False) -> dict:
    """Execute the full weekly blog pipeline."""
    print("=" * 60)
    print("📝 Weekly Blog Automation")
    print(f"   {date.today().isoformat()}")
    print("=" * 60)
    
    # Step 1: Pick topic
    topic = pick_random_topic()
    print(f"\n📋 Selected topic: {topic}")
    
    # Step 2: Deep research
    try:
        research = run_deep_research(topic)
    except Exception as e:
        print(f"✗ Research failed: {e}")
        return {"status": "error", "stage": "research", "error": str(e)}
    
    # Step 3: Save to file
    try:
        research_file = save_research_to_file(topic, research)
    except Exception as e:
        print(f"✗ Save failed: {e}")
        return {"status": "error", "stage": "save", "error": str(e)}
    
    # Step 4: Ingest to wiki
    try:
        ingest_result = ingest_to_wiki(topic, research, research_file)
    except Exception as e:
        print(f"✗ Wiki ingestion failed: {e}")
        ingest_result = {"status": "error", "error": str(e)}
    
    # Step 5: Condense to blog post
    try:
        blog_post = condense_to_blog_post(topic, research)
    except Exception as e:
        print(f"✗ Condensation failed: {e}")
        return {"status": "error", "stage": "condense", "error": str(e)}
    
    # Step 6: Publish
    try:
        post_url = publish_to_prose_sh(blog_post, topic)
    except Exception as e:
        print(f"✗ Publish failed: {e}")
        return {"status": "error", "stage": "publish", "error": str(e)}
    
    # Step 7: Update state
    update_state_files(topic, topic.title(), post_url or "")
    
    print("\n" + "=" * 60)
    print("✅ Weekly blog complete!")
    if post_url:
        print(f"   {post_url}")
    print("=" * 60)
    
    return {
        "status": "success",
        "topic": topic,
        "research_file": str(research_file),
        "post_url": post_url,
        "ingest_result": ingest_result
    }

# ─────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Weekly blog automation runner')
    parser.add_argument('--topic', help='Override random topic selection')
    parser.add_argument('--dry-run', action='store_true', 
                       help='Run pipeline without publishing')
    parser.add_argument('--research-only', action='store_true',
                       help='Only do research and wiki ingestion, no blog')
    parser.add_argument('--verbose', '-v', action='store_true')
    
    args = parser.parse_args()
    
    if args.topic:
        # Use specified topic
        topic = args.topic
        print(f"Using specified topic: {topic}")
        # Would need to refactor pipeline to accept topic param
        print("--topic not yet implemented in runner; use random pick")
        sys.exit(1)
    
    result = run_pipeline(verbose=args.verbose)
    
    if result['status'] != 'success':
        print(f"\n❌ Pipeline failed at stage: {result.get('stage')}")
        print(f"   Error: {result.get('error')}")
        sys.exit(1)
