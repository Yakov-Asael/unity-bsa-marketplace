# Release refresh (each Salesforce release, by Yakov)

Salesforce ships three releases a year (Spring ~Feb, Summer ~Jun, Winter ~Oct) and changes Flow in most of them. This routine keeps `release-notes-watchlist.md` and the standards current. Run it in a Claude Code session on a branch of this repo, when the release reaches sandboxes.

1. **Read the official release notes** (help.salesforce.com, Release Notes for the new release): Flow, Automation, Platform/Customization, Security and Identity, and the release updates list. Add Unity's own release deck if there is one.
2. **Keep only what changes how we build:** a new or retired element, a new limit or default, a save-time check, a deprecation (Process Builder, workflow, API versions), a release update that touches flows or access. Skip UI tweaks and features the org doesn't license.
3. **Check it against the org** when it matters: API version available in UAT, whether a beta is enabled.
4. **Update the files:**
   - `release-notes-watchlist.md`: add the items with one line each on what to do; update **Covers** and **Next release due**.
   - `metadata-standards.md`: turn any item that is now a rule into a rule, tagged `[RN <release>]`.
   - `config/policy.json` or `scripts/scan.py` only when a rule should be enforced; add a test with it.
   - `../unity-flow-reviewer/references/flow-standards.md` if the Flow Standards doc changed.
5. **Open a PR** into `develop` titled `chore(unity-metadata-builder): <release> release notes`. Never apply it silently: the PR is the approval.

The skill warns analysts at the start of a build when **Next release due** has passed, so a missed refresh is visible.
