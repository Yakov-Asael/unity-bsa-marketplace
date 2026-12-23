# Standards per type

Tags: **[FS]** Flow Standards doc (V2 wins over v1.0) · **[RN]** release-notes deck · **[SF]** Salesforce/connector guidance · **[ORG]** observed in the ironSource org · **[P]** proposed in the plan and approved by Yakov (Nov 2026). `scripts/scan.py` enforces the rules marked ⛔ (blocks) and ⚠ (warns).

## Every type
- Description on every component: what it's for and the story ID or design name. ⛔ for fields and flows [FS][P]
- No hardcoded record IDs anywhere: DeveloperName lookup, Custom Metadata, Custom Settings or Custom Labels ⛔ [FS]
- Prefer standard and existing components (reuse recon) [P]
- Access through permission sets, never profiles ⛔ [P][RN]
- Permissions, page layouts, email templates and email alerts are **recommend-only**: Claude writes the recommendation, the analyst applies it in Setup ⛔ [P]

## Custom field
- API name `Snake_Case_Words__c`; prefixes only for integrations (`WD_`, `NS_`); label = API name with spaces ⚠ [ORG 55%][P]
- Help text: one plain sentence that adds more than the label ⚠ [SF] (only 4% of org fields have it [ORG])
- Picklists restricted by default; a global value set when the values are shared [SF][ORG 69% restricted]
- Object at ≥95% of 800 fields: warn, suggest reuse, consult the lead [P]
- External ID only for integration keys [SF]
- No type change on a populated field without the lead [P]

## Custom object
- Description that reads like documentation (purpose, key fields, rules, use), under 50 words; refresh it when its fields or validation rules change, with the analyst's OK [SF]
- AutoNumber name field for logs and transactions, Text for named things [SF]
- `enableReports`, `enableSearch`, `enableActivities`, `enableHistory` on for user-facing objects [SF]

## Validation rule
- Name: `<Purpose>` in Snake_Case without `__c` (e.g. `Require_Close_Reason`) [SF]
- Include the integration bypass `NOT($Permission.<Bypass_Custom_Permission>)` when integrations update the object (org pattern: `Skip_Account_Validations_Integration_User`, used in 39 rules) [ORG]
- Error message says what to do, shown at the field when there's one field [SF]
- Formula validated with the connector's dry run before saving [SF]

## Permission set (recommend only)
- Name `<Feature>_<Access>` (e.g. `Credit_Check_Edit`), with a description of who gets it [P]
- Least privilege: read before edit; no View All / Modify All without the lead [SF]
- Never field permissions on required fields; formula fields read-only [SF]
- After the build, check access in Object Manager's **Field Access** view [RN]

## Global value set / picklist values
- Value API names keep the user's spelling, spaces included [SF]
- Adding values: send the complete current list (full replace) [SF]

## List view
- Manual path. Label under 40 characters; share with the narrowest group that needs it [SF]

## Page layout and assignment (the analyst sets it)
- Add fields to an existing section; field behavior `Edit` / `Required` / `Readonly` [SF]
- Prefer Dynamic Forms on Lightning pages when the object already uses them [SF]

## Flow
- Label `[Object] - [Trigger Type] - [Brief Description]` ⚠; API name `[Object]_[TriggerType]_[Process]` [FS]
- One flow per object and trigger context; order with the Trigger Explorer; before-save for field updates on the same record, after-save for actions and related records [FS V2]
- Specific entry criteria; "only when updated to meet the condition" [FS V2]
- Picklist fields in an entry formula need `TEXT()`: `ISBLANK(TEXT({!$Record.Field__c}))`, never `ISBLANK({!$Record.Field__c})` (rejected on save) [SF][ORG Nov 2026]
- A run-asynchronously path needs an entry condition with **Is Changed** (or "only when updated to meet the condition"); a formula with `ISCHANGED` isn't accepted [SF][ORG Nov 2026]
- The flow runs as the user who saved the record, including its async path. Anything user-specific (email sender, `{{{Sender.*}}}` merge fields, owner) follows that user: design for the integration user that triggers it in production [SF][ORG Nov 2026]
- Check the design's labels against the org: a label can sit on a repurposed field with a different API name (e.g. "SMB AI Answer" is `Case.Upload_Failure_Reason__c`) [ORG]
- No DML or Get Records inside loops: collect, then one DML [FS] (the reviewer checks this)
- Fault path on every Create/Update/Delete to `Subflow_Log_Error` with `txtErrorMessage={!$Flow.FaultMessage}`, `txtFlowName`, `txtRecordId` (all three) ⛔ [FS][ORG]
- Fault path on every Get Records and action call (email, Slack) too ⛔ B24 [P, Dec 2026]
- The logger is reached only through fault connectors (an Assignment on the fault path before it is fine); never on a success path, where it logs an empty row ⛔ B25 [P]
- Never build or call another logger (`*_Log_Error`) ⛔ B26 [P]
- Screen flows: log the fault **before** showing the error screen, not on its Close button [P]
- No leftovers: every variable, formula and output is used ⚠ W1; no literal `TRUE`/`FALSE` placeholders in formulas ⚠ W2. Generated flows get the same review [P][RN: Unused Resources filter]
- Fewer queries: use lookup references (`{!Get_Leaver.Manager.IsActive}`) instead of another Get Records; skip a Get whose result the path doesn't use [FS][P]
- Built as Draft; the analyst activates ⛔ [P]
- No Process Builder or workflow rules ⛔ [RN: 49 PBs and 96 rules still to migrate]
- Resource prefixes `var_`, `rec_`, `col_`, `for_`, `con_`; elements `Get_`, `Dec_`/`Check_`, `Assign_` [FS V2]
- Logic repeated more than twice → subflow `Subflow_<Purpose>` [FS V2]. A subflow called from one place is not justified: keep it in the caller [P]
- **Fewer flows:** each new flow justifies why it isn't a step in an existing or planned flow; more than 5 new flows for one feature → lead consult [P]
- Build in **slices** of at most 5 components and 2 flows, one approved slice at a time [P]
- Send Email by template name, never template ID [RN]
- An email alert doesn't log an EmailMessage on the record, so its delivery can't be read back. When the email must be traceable, use the Send Email action with `logEmailOnSend` and `relatedRecordId`; otherwise verify through Email Log Files [SF][ORG Nov 2026]

## Email template and email alert (recommend only)
- Clone the existing team template when there is one; keep its header, signature and CSAT row [ORG]
- No `{{{Sender.*}}}` merge fields in automated emails: the sender is whoever triggered the flow. Use a fixed team signature [ORG Nov 2026]
- Sender is an Org-Wide Email Address that exists in UAT and Production (check both; the design's address may not exist) [ORG]
- Name the alert `<Object>_<Purpose>_Email_To_<Recipient>`, with a description [P]
- Reviewer gate: `unity-flow-reviewer` zero-tolerance pass and ≥85/100 to build [P]
- No Apex: logic too complex for Flow is a developer ticket ⛔ [P]
