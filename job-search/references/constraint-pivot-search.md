# Constraint-Based Pivot Search

When the user rejects a job listing for a specific constraint, don't just move on — immediately search for similar roles that lack that constraint.

## Common Rejection Reasons and Pivot Strategies

### Shift Schedule (e.g., "third shift won't work")
- **Pivot:** Search for the same role type with explicit "day shift", "business hours", "first shift", or "daytime working hours" terms
- **Exclude:** Add `-third shift -night shift -11:00 PM -overnight` to queries
- **Note:** Some companies (Canonical) explicitly advertise "Daytime working hours" as a benefit — worth targeting
- **Watch for:** "follow-the-sun" models often imply shift work even if not explicitly stated

### Location / Time Zone Restriction (e.g., "must reside on West Coast")
- **Pivot:** Check if the company has an AMER/East equivalent role, or search for similar roles at other companies without the restriction
- **Note:** Many cloud-native startups (Chainguard, Akuity) hire regionally — check if they have postings for other time zones

### Clearance / Citizenship Requirement
- **Pivot:** Most federal contractor roles require US citizenship + clearance. These are often Mirantis, IBM, Red Hat government divisions. Search for the same company's non-government roles, or the same role at non-government-focused companies.

### Company Culture / Hiring Process Concerns (e.g., "Canonical's academic screening")
- **Pivot:** Search for the same tech stack at companies with different hiring approaches. The open-source infrastructure space has multiple employers: SUSE, Red Hat, Chainguard, Mirantis, Upbound, Akuity, CloudLinux, vCluster Labs.

## Workflow

1. **Identify the constraint** — name it explicitly ("you said the shift won't work")
2. **Search with constraint-exclusion** — modify queries to exclude the rejected pattern
3. **Expand company pool** — if the constraint is company-specific (e.g., Canonical's hiring process), search for the same role type at other companies
4. **Present pivots with constraint annotations** — note why each result avoids the original issue

## Good Queries for "Similar Role, Different Constraint"

When searching for Linux/cloud support roles with normal hours:

```
"support engineer" Linux Kubernetes Docker remote USA hiring 2026 -"third shift" -"night shift"
"technical support engineer" cloud infrastructure remote full-time day shift -EMEA -"west coast only"
site:greenhouse.io OR site:lever.co OR site:ashbyhq.com "support engineer" Linux remote United States
```

## Key Employers in Linux/Cloud Support Space

| Company | Stack | Notes |
|---------|-------|-------|
| Canonical (Ubuntu) | Linux, OpenStack, K8s, Ceph | Global remote, daytime hours, academic hiring process |
| Mirantis | OpenStack, K8s, Ceph | Often has government contracts with shift work + clearance |
| SUSE | Linux, K8s | German company, remote, may require German language for some roles |
| Chainguard | Docker, K8s, supply chain security | Regional hiring (West/East), good pay ($128-140K) |
| Upbound | K8s, Crossplane | Remote US, GV-backed startup |
| Akuity | K8s, Argo CD, GitOps | Remote NA, time-zone restricted |
| CloudLinux | Linux hosting (CentOS/RPM) | Traditional sysadmin-adjacent, remote |
| vCluster Labs | K8s, virtual clusters | Canada-only, startup |
| Red Hat | Linux, OpenShift, K8s | IBM-owned, often requires US presence |
