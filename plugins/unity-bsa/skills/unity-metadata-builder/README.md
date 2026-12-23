![Metadata Builder banner](./assets/banner.png)

# unity-metadata-builder

Builds Salesforce metadata in the **ironSource UAT sandbox** through the UAT build connector ("Salesforce Beta Grow UAT"): fields, objects, validation rules, global picklists and Flows. Permissions, page layouts, email templates and email alerts are recommend-only: the analyst applies them in Setup and the skill verifies. Without the connector it stops: no CLI fallback. Promotion to production stays in **Gearset**.

## How it works

0. **Standards check:** warns when a newer Salesforce release is out than the standards cover.
1. **Spec gate:** a design with acceptance criteria, plus an understanding check (an ISITBA story is optional during the Jira transition). Nothing is built from one sentence.
2. **Reuse recon:** suggests existing fields, flows, subflows and permission sets. Suggestions, not blocks.
3. **Flow review:** `unity-flow-reviewer` zero-tolerance pass and at least 85/100.
4. **Build Plan:** the design as an epic split into slices (at most 5 components and 2 flows each), a justification for every new flow (more than 5 → lead consult), open questions with proposed fallbacks, and the recommended permission and layout steps; the analyst types `approve build plan`.
5. **Build, one slice at a time:** every payload is self-reviewed and scanned, every change is read back, each slice ends with a summary and links, and the next starts after `approve slice N`. The connector can't do something → the manual Setup steps, then verification.
6. **Hand-offs:** a flow chain diagram (3+ flows), QA scenarios and a Gearset component list.
7. **Session summary:** what was built, what's waiting in Setup, next steps (an Artifact when available).

## Guardrails (plugin hook, `hooks/hooks.json`)

- Metadata writes only on UAT, after an Organization query through the same connector.
- No Apex, no Process Builder or workflow rules, no Active flows in a payload.
- No permission, profile, page-layout, email template or email alert writes: recommend only.
- No `sf data` record writes while this skill is running: test on an approved test record.
- Every flow Get Records, DML and action has a fault path to `Subflow_Log_Error`, which is never on a success path, and no other logger is built or called. Unused resources and literal TRUE/FALSE placeholders are flagged.
- No `sf` deploys and no git branch/commit/push in the Salesforce org repo: Gearset only.
- Record writes outside UAT are blocked while this skill is running.
- The rules, scripts and hooks can't be edited from a session; changes go through a PR.

Release refresh: each Salesforce release, Yakov runs `references/release-refresh.md` and opens a PR.

Tests: `python3 -m unittest discover -s plugins/unity-bsa/skills/unity-metadata-builder/scripts -p 'test_*.py'`

## Triggers

build flow, create field, custom object, validation rule, permission set, FLS, picklist value, page layout, layout assignment, list view, build in UAT.

## References

- `references/spec-gate.md`: design, inventory and understanding check
- `references/reuse-recon.md`: read-only queries for reuse suggestions
- `references/build-plan-template.md`: the approval screen
- `references/connector.md`: the exact connector call for each type
- `references/metadata-standards.md`: rules per type, with sources
- `references/manual-paths.md`: Setup steps and verification queries
- `references/handoff-templates.md`: QA, Gearset and lead consult
- `references/release-notes-watchlist.md`: Summer '26 / Winter '27 items that change how we build
- `config/policy.json`: build orgs, thresholds and blocked types
