"""
Output formatting for job search results.
"""

from typing import List, Dict
from datetime import datetime


def format_jobs_report(jobs: List[Dict]) -> str:
    """
    Format jobs into a readable report.
    
    Args:
        jobs: List of job dictionaries
        
    Returns:
        Formatted report string
    """
    if not jobs:
        return "No matching remote support engineer jobs found.\n"
    
    lines = [
        f"# Remote Support Engineer Jobs Report",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Found {len(jobs)} job(s)",
        "",
        "---",
        ""
    ]
    
    # Group by source
    by_source = {}
    for job in jobs:
        source = job['source']
        if source not in by_source:
            by_source[source] = []
        by_source[source].append(job)
    
    source_names = {
        'wwr': 'We Work Remotely',
        'remotive': 'Remotive',
        'jobicy': 'Jobicy',
        'workingnomads': 'Working Nomads'
    }
    
    for source in ['wwr', 'remotive', 'jobicy', 'workingnomads']:
        if source in by_source and by_source[source]:
            lines.append(f"## {source_names.get(source, source.title())}")
            lines.append("")
            
            for job in by_source[source]:
                lines.extend(_format_job_entry(job))
                lines.append("---")
                lines.append("")
    
    return "\n".join(lines)


def _format_job_entry(job: Dict) -> List[str]:
    """Format a single job entry."""
    lines = [
        f"**{job['title']}**",
        f"*{job['company']}*",
        f"[Apply]({job['url']})",
        "",
        f"{job['description'][:200]}{'...' if len(job['description']) > 200 else ''}",
        "",
        f"Source: {job['source']} | Posted: {job['posted_date'] or 'Unknown'}"
    ]
    return lines


def format_job_entry(job: Dict) -> str:
    """Format a single job entry as plain text."""
    lines = _format_job_entry(job)
    return "\n".join(lines)