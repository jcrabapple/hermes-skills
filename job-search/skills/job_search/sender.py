"""
Email sender for job search reports.
"""

from typing import Optional
import sys
sys.path.insert(0, '/tmp')
import hermes_tools


def send_report(email: str, report: str, job_count: int) -> bool:
    """
    Send job search report via email using AgentMail.
    
    Args:
        email: Recipient email address
        report: Report content to send
        job_count: Number of jobs found
        
    Returns:
        True if sent successfully
    """
    try:
        subject = f"Daily Remote Support Engineer Jobs Report ({job_count} positions)"
        
        # Use AgentMail tool via hermes_tools
        result = hermes_tools.agentmail(
            to=email,
            subject=subject,
            body=report
        )
        
        # Check if successful
        if isinstance(result, dict):
            if result.get('success') is True:
                print(f"Report sent successfully to {email}")
                return True
            elif 'success' in str(result).lower() and 'true' in str(result).lower():
                print(f"Report sent successfully to {email}")
                return True
        
        print(f"Failed to send report: {result}")
        return False
            
    except Exception as e:
        print(f"Error sending email: {e}")
        import traceback
        traceback.print_exc()
        return False


def send_report_manual(email: str, report: str, job_count: int) -> bool:
    """
    Send report manually (fallback if AgentMail tool unavailable).
    
    Args:
        email: Recipient email address
        report: Report content to send
        job_count: Number of jobs found
        
    Returns:
        True if sent successfully
    """
    try:
        print(f"\n=== EMAIL REPORT FOR {email} ===")
        print(f"Subject: Daily Remote Support Engineer Jobs Report ({job_count} positions)")
        print("Body:")
        print(report)
        print("=" * 50)
        print("Copy the above content and send to your email manually.")
        print("=" * 50)
        
        return True
        
    except Exception as e:
        print(f"Error preparing manual report: {e}")
        return False