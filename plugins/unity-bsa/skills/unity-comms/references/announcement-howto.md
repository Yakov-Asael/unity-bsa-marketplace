# Announcement + How-To Email

Pattern for go-live announcements that also teach the audience how to use the new thing. Modeled on the "New Aura App approval is live" email (Noam Abutbul, Nov 2026), which is the team's reference example.

## When to use
A new process, button, tab, or automation goes live and a wide audience (sales, GTM, ops distribution lists) must know what changed and how to act. One email announces it and teaches it, so nobody needs a second message or a meeting.

## Structure (in order)

1. **Subject** - `<Feature> is live! <Do X once, get Y>`. Names the thing and the payoff. One emoji at most, only in the subject.
2. **Headline + one-line promise** - what is live, then the single sentence of value ("One button to submit an app. The platform does the rest.").
3. **Go-live tag** - small label: `Go-live · <Process name>` and the flow in one line (`Submit → Platform → App Status`).
4. **What you save** - 2 to 3 before/after numbers (`20 → 5 min`, `4 → 1 screens`). Label each as *measured* or *target*. Never present a target as a result.
5. **What does not change** - one line of reassurance (reports, dashboards, data stay the same). Removes the main fear before the steps.
6. **Numbered sections (01, 02, 03...)**, each answering one question:
   - **How to do it** - numbered steps, one action per step, bold the exact button or field label, one screenshot per key step.
   - **Where to track it** - which tab or view, and whether it is read-only.
   - **What happens after** - a short timeline that names who acts at each step (`You` vs `Platform`), and flags steps that are not live yet ("coming next").
   - **Edge cases** - resubmit, retry, handover. Format: situation in bold, then the fix. Always end with who to contact.
7. **Training link** - one clear link to the slides or recording.
8. **Credits** - thank the teams that built it, by name and role.
9. **Support line** - "Questions or something not working? Please reach out." plus the contact.
10. **Signature** - name, role, team.

## Rules
- The reader should be able to act after one read. Steps come before background.
- One action per step; exact UI labels, copied from the real screen.
- Screenshots must show the real screen. If captured in UAT with test data, say so in a caption.
- State what is read-only so nobody looks for an edit button.
- Mark anything not live yet. Do not describe future steps as current.
- Audience is mixed, so no internal object or API names in the steps. Use the label the user sees.
- Keep the body free of emojis. Visual structure comes from numbered sections, tags, and short callouts.

## Format notes
- Default output is plain text or Markdown the user can paste into Gmail.
- If asked for an HTML email: single column, 600px wide, inline styles only, Salesforce blue `#0176d3` for accents, with text fallback for every image. For Salesforce alert-style HTML, see the `unity-sfdc-mockups` email template instead of duplicating it here.
- Screenshots and links are placeholders until the user supplies them. Mark them `[screenshot: <what it shows>]` and `[link: <what it opens>]`. Never invent numbers, names, or URLs.

## Skeleton

```
Subject: <Feature> is live! <Do X once, get Y>

<Feature> is live: <one-line promise>

Go-live · <Process>
<Step> → <Step> → <Step>

What you save
- <Metric>: <before> → <after> (<measured | target>)

What does not change: <one line>

01 How to <do it>
1. <Action with **Button Label**>
   [screenshot: ...]
2. <Action>
3. <Action>

02 Track it in <place>
<What they see.> This is read-only: <who updates it>.

03 What happens after you click
1. You: <action>
2. Platform: <action>
3. Platform (coming next): <action>

04 Edge cases
- <Situation>: <fix>. Still stuck? Contact <team>.

Training: [link: <slides>]

Thanks to <names and roles>.
Questions or something not working? Please reach out.

<Name>
<Role>, <Team>
```
