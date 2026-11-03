# Title Expansion Strategy for Exclusion-Based Searches

When the user wants a job title but excludes a common requirement (e.g., "Technical Support Manager without management experience"), don't just filter — expand into alternative titles that inherently lack that requirement.

## The Problem

"Technical Support Manager" almost always requires 2-5+ years of people management experience. Searching for it and filtering out management requirements yields near-zero results because the title *implies* management.

## The Strategy

Expand into adjacent titles that carry similar responsibilities but are structured as individual contributor or lead roles:

### Manager → Lead / Senior IC Mappings

| Target Title | Alternative Titles to Search | Why |
|---|---|---|
| Technical Support Manager | Technical Support Lead, Senior Technical Support Engineer, Escalation Engineer, Support Engineer Lead | Lead roles are stepping stones — similar scope, no people management |
| Support Manager | Customer Success Manager, Technical Account Manager, Solutions Engineer | Customer-facing technical roles, often IC |
| IT Manager | IT Lead, Senior IT Support Engineer, IT Operations Lead | Lead = management-adjacent without direct reports |
| Engineering Manager | Tech Lead, Staff Engineer, Principal Engineer | IC leadership track |

### Search Query Patterns

For "Technical Support Manager without management experience":

```
# These find IC/lead roles with similar scope:
"technical support lead" remote "$" 2026
"senior technical support engineer" remote "escalation"
"escalation engineer" remote SaaS
"support engineer lead" OR "support team lead" remote
"customer success manager" remote "technical support"
"technical account manager" remote SaaS
"solutions engineer" remote "support background"
```

### IC Flag Phrases in Listings

These phrases in job descriptions signal the role is IC or management-optional:
- "Individual Contributor" or "IC role"
- "No direct reports"
- "Player-coach" (sometimes — still check requirements)
- "Hands-on" (indicates IC work, but can coexist with management)
- "Technical leadership without people management"
- "Senior IC" or "Staff level"

### Management-Required Phrases (Filter These Out)

These phrases signal hard management requirements:
- "X+ years managing teams"
- "People management experience required"
- "Direct reports"
- "Hiring, onboarding, and performance management"
- "Team leadership" in the requirements section

## Example: Technical Support Manager Search Results

Searched for "Technical Support Manager" remote — found ~80% require management experience. Key findings:

| Company | Title | Mgmt Required? | Pay | Notes |
|---|---|---|---|---|
| Suno | Technical Support Lead | No (IC) | $70K-$120K | Explicitly labeled "Individual Contributor" |
| Metronome | Technical Support Manager | Not explicit | $80K-$120K | Focus on debugging + process improvement |
| Greenhouse Software | Technical Support Manager | Yes (2 yrs) | $79K-$107K | But says "don't meet 100%? Apply anyway" |
| Promenade | Technical Support Manager | Yes (3 yrs) | $90K-$100K | Player-coach, still requires management |
| Tenable | Technical Support Manager | Yes (3 yrs) | $102K-$136K | Hard requirement, asked in application |
| RADAR | Deployment TSM | Yes (3 yrs) | $120K-$150K | Explicit people management |

**Takeaway:** The Suno "Technical Support Lead" listing was the best match — it's the same scope as a manager role but structured as an IC. Always search for "Lead" and "Senior" variants alongside "Manager."
