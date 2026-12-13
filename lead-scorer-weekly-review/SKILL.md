---
name: lead-scorer-weekly-review
description: "Review the upcoming LinkedIn editorial calendar and saved B2B prospect lists in a connected Lead Scorer workspace."
version: "1.0"
---

# Lead Scorer weekly review

Use this workflow when the user asks for an acquisition review, a LinkedIn content calendar check, or a prospect-list review. It summarizes records already in the selected workspace. Scheduling, outreach, enrichment, and CRM edits belong in separate workflows.

## Connect Lead Scorer

The workspace owner can add a read-only server entry under the existing `mcp_servers` block in Hermes `config.yaml`:

```yaml
mcp_servers:
  lead-scorer:
    url: https://mcp.lead-scorer.com/mcp
    auth: oauth
    tools:
      include:
        - get_content_calendar
        - get_lead_lists
        - get_leads_from_list
      resources: false
      prompts: false
```

Sign in with `hermes mcp login lead-scorer` and choose the intended Lead Scorer workspace in the browser. Review the requested access there. If a previously connected workspace changes, ask the owner to reconnect. Use the existing connection if it already exposes these read tools.

## Run the review

1. Confirm which workspace and reporting period the user wants. When no period is given, use the next seven calendar days in the user's timezone.
2. Use `get_content_calendar` for the reporting period and group visible content by scheduled date and status. If the workspace does not expose Content Studio, flag that section as unavailable.
3. Use `get_lead_lists` for the names and counts of saved lists. Use `get_leads_from_list` only for a list the user selected. If results are paginated or filtered, identify which records the summary covers.
4. Present upcoming LinkedIn posts, prospect lists that need review, and the next decisions for the team. Mark ambiguous dates, empty results, and access errors separately. Identify the records behind each recommendation with their supplied link or ID.

If a tool fails, report what was inaccessible and complete any remaining read that can still run. Keep private contact details out of shared summaries unless the user specifically asks for them.

[Lead Scorer MCP guide](https://lead-scorer.com/docs/mcp) · [Official Lead Scorer Outreach plugin](https://github.com/nymphar-ai/lead-scorer-plugin)
