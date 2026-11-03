"""
Job Search skill for finding remote support engineer positions.
"""

import sys
sys.path.insert(0, '/tmp')
import hermes_tools

# Import functions from submodules
from .core import (
    search_remote_jobs,
    filter_support_jobs,
    fetch_feed,
    filter_jobs,
    is_recent
)
from .formatter import (
    format_jobs_report,
    format_job_entry
)
from .sender import (
    send_report,
    send_report_manual
)

__all__ = [
    'search_remote_jobs',
    'filter_support_jobs',
    'fetch_feed',
    'filter_jobs',
    'is_recent',
    'format_jobs_report',
    'format_job_entry',
    'send_report',
    'send_report_manual',
]