# Hand-off templates

There's no official channel yet: give the analyst the text, and they choose where to send it (Jira comment on the story, Slack or DM).

## Gearset promotion (after every successful build)

Claude never creates branches, commits or deploys. Promotion to production is the analyst's Gearset comparison and deployment.

```markdown
**Ready for Gearset: <ISITBA-n or design name> <title>**
Built in ironSource UAT on <date> by <analyst>, verified by read-back.

Components to include in the Gearset comparison (UAT → Production):
| Type | API name | New / changed |
|---|---|---|
| CustomField | Account.Credit_Check_Status__c | new |
| PermissionSet | Credit_Check_Edit | changed (applied by the analyst) |
| Layout | Account-Account Layout | changed (applied by the analyst) |
| EmailTemplate / WorkflowAlert | <Name> | new (applied by the analyst) |

Flows: deploy as built; activation is a separate step after the bulk test.
Flow review: <score>/100, zero-tolerance ✅. Production needs 100/100 including the 200-record bulk test.
Test evidence: <link to QA tracker rows>
Process Map / ERD updated: <yes/no/n.a.>
```

## Slice summary (after every slice)

```markdown
**Slice <n>/<total> built: <goal>**
| Component | Link | Read-back |
|---|---|---|
| <API name> | <Flow Builder or Setup link, latest version> | ✅ matches the plan |
**Check it in UAT:** <2-3 concrete things to open and look at>
**Next:** slice <n+1>, <goal>. Reply **approve slice <n+1>** when you've checked this one.
```

## Flow chain (features with 3+ flows)

A Mermaid diagram (or an Artifact when available) of which flow starts or calls which: solid arrows for subflow calls, dashed for "starts when a record is saved". Under it, one line per flow on what it does, then the activation order: called flows first, callers last, because Salesforce won't activate a flow whose subflow is inactive.

```mermaid
flowchart LR
  A[User_Deactivation_Offboarding] --> B[Offb_Create_Request]
  B --> C[Offb_Send_Alert]
  D[Reassign screen flow] -. Status = Processing .-> E[Request_Processor]
```

## QA (always)

Hand off to `unity-qa-debug` Mode B with: the design and its acceptance criteria, the component list, and these mandatory scenarios: positive, negative, null/blank values, a user without the permission set, the fault path (force an error and confirm a row in `ErrorObject__c`), the 200-record bulk update, and a run as the integration user that triggers it in production (the flow runs as whoever saved the record). For emails: confirm delivery in the inbox or Email Log Files, since alerts leave no EmailMessage.

## Consult the lead (Yakov)

Use for: an object at 95% of its field limit or more, a flow change on a high-volume object, a field type change on a populated field, anything destructive, or a design question the spec doesn't answer. These are recommendations, not blocks, except where the guardrails block.

```markdown
**Consult: <ISITBA-n or design name>, <one-line topic>**
What I want to build: <one paragraph>
Why I'm asking: <the risk, with numbers, e.g. "Case has 794/800 custom fields">
Options I see: 1) <reuse X>, 2) <build Y>, 3) <defer>
What I need from you: <decision>
```

## Session summary (end of every session)

Publish it as an Artifact when the session has the Artifact tool; otherwise give it as Markdown. One per session, updated if the session continues.

```markdown
## Session summary: <ISITBA-n or design name> <title>, <date>
**Built and verified in UAT:** <component, read-back result>
**Recommended, waiting for you in Setup:** <R1 field access …, R2 layout …> (verified: yes / not yet)
**Manual steps:** <list views, emails, anything the connector couldn't do>
**Test records created or changed:** <record, what changed, how to restore> (none: say none)
**Not done and why:** <blocked, deferred, out of scope>
**Hand-offs:** QA <sent / pending>, Gearset <ready / pending>
**Next steps:** 1) … 2) …
```

## Optional

- Demo for stakeholders: `unity-presentations`.
- Stakeholder update: `unity-comms`.
