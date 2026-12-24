# Build Plan (one screen, needs explicit approval)

Show this before the first write. Build only after the analyst replies **approve build plan**, then one slice at a time, each after **approve slice N**. Any change to the plan needs a new approval.

The design is the epic; each slice is a story that can be built and checked on its own: at most 5 components and 2 flows. Small designs are one slice.

```markdown
## Build Plan: <ISITBA-n or design name> <title>
**Org:** ironSource UAT (00DS800000RMC7sMAH, sandbox), confirmed <time> by Organization query
**Spec:** <PRD/TDD link> · design ✅ build-ready · understanding check ✅

**Slices** (built in this order, one at a time):
| Slice | Goal (what you can check after it) | Components |
|---|---|---|
| 1 | Credit status can be stored and seen | #1 |
| 2 | Status is set when the limit changes | #2 |

| # | Slice | Type | API name | Change | Reused? | Build route |
|---|---|---|---|---|---|---|
| 1 | 1 | CustomField | Account.Credit_Check_Status__c | new Picklist (restricted) | new | connector |
| 2 | 2 | Flow | Account_AfterUpdate_SetCreditStatus | new, Draft | uses Subflow_Log_Error | connector |

**Flows:** <N> new (minimum needed: <M>). Why each new flow isn't a step in an existing or planned flow: <#2: no after-update flow on Account for this context yet; Trigger Explorer order checked>. Over 5 new flows → lead consult first.
**Open questions** (not answered; I build the fallback only after you say yes):
| Question | Proposed fallback |
|---|---|
| <Slack channel for alerts?> | <email the manager until the channel is known> |

**Order inside a slice:** value sets → objects → fields → validation rules → flows. List views are manual.

**Recommended for you to apply in Setup** (Claude doesn't write these; I verify after you say done):
| # | What | Recommendation |
|---|---|---|
| R1 | Field access | `Credit_Check_Edit` (existing): read/edit on #1. No profiles |
| R2 | Page layout | Account Layout → section "Credit": #1, behavior Edit |
**Suggestions accepted:** <list> · **declined:** <list>
**Risks:** <high-volume object? field count %? integrations updating this object?>
**Flow gate:** reviewer score <n>/100, zero-tolerance ✅ (build needs ≥85 and all zero-tolerance rules)
**Rollback:** current definitions read before update are kept in this session's notes; new components are removed in Setup (deletes aren't available through the connector).
**After each slice:** read-back of each item → slice summary with links → you check it in UAT → **approve slice N+1**. After the last slice: you apply R1, R2… → I verify them → flow chain (3+ flows) → hand-offs (QA, Gearset) → session summary.

Reply **approve build plan** to start with slice 1.
```
