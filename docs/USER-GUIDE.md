# User guide

How an owner puts a Grok Bot under release management with this template.

## Why this matters

Bots change by prompt edits. Those edits have no history, no review, and no test. This gives each bot a version, a changelog, a reviewable pull request, regression tests before anything is applied, and an explicit human approval.

- It catches regressions. A bot went from no version skill to v0.1.0 with 6 of 6 checks. A deliberately broken release was held.
- It leaves an audit trail: the pull request, the changelog, and the approval in the bot's chat.
- It is safe for shared and team bots. On a shared bot, only the owner or a manager who is on the approvers list of the last approved release can run the evals, run the regression check, or approve, in that bot's chat. Other users of the bot are refused.
- The same process works across many bots.
- It is easy for other solution architects to adopt: copy this template and follow the steps below.

## Regression prevention

This is the point of the template. A change that breaks a behavior the bot already had is caught before it is applied.

A regression here is a case that passes on the installed skill and fails on the candidate. The results table names each one. A required regression is a Hold.

### Put the prompt in a core skill

The bot's working instructions live in a `<slug>-core` skill, not in the profile. The profile stays one line that points at that skill. Prompt changes then go through a pull request and these tests before they are applied.

### Cases that must keep working

Write 10 to 20 core cases for the behaviors the bot must keep: call prep, drafts, secrets, facts, and the hard rules. Mark the critical ones required. Optional cases are reported and do not block.

`runs` in `bot.yaml` is how many times each case runs on each side. Use 3. A case passes when more than half the runs pass (2 of 3). One odd reply does not fail the case.

Cost: cases x runs x 2 sides on every release. 15 cases at 3 runs is 90 eval runs.

Every release runs every case, not only the cases tied to the skill that changed. The core cases are the regression net.

### After something else changes

Type `run the regression check` after a platform, model, connector, or memory change. That runs every case on the installed skills only, lists the failures, and changes nothing. Use it when there is no release to compare.

### Turn every miss into a test

When the bot gets something wrong, add an eval case for that miss in the next pull request. The commented block at the bottom of `evals/cases.yaml` shows the shape. The same miss should not come back.

### Still outside the net

Connectors, memory, and platform changes stay invisible between checks. Evals only start from a message the owner types, so nothing runs nightly.

## Knowledge skills

A knowledge skill holds facts, not steps. The core skill is how the bot works. A knowledge skill is what the bot should know: product notes, links, a glossary.

Keep them separate so you can update facts without touching the instructions. The diff stays small, and eval cases check that the facts are used.

Name the main one `<slug>-reference`. A bot can have several. Each one must be listed in `managed_skills`, or it is not applied.

## Bot description

`DESCRIPTION.md` is the bot's description. On Approve it is applied with the bot's own profile update. Description only. Name, title, avatar, and settings stay as they are.

Evals cannot test the description. A description change is called out in the summary. When only the description changed, the results say it was not part of the eval run.

## How it works

1. A pull request that changes `bots/<slug>/` merges.
2. That bot's GitHub pr-merged routine wakes the bot.
3. The bot posts a short release summary in its own chat.
4. The owner types `run the evals`.
5. The bot runs every eval case `runs` times with the new skills (candidate) and `runs` times without them (installed). A majority of runs passes the case.
6. The bot shows a pass/fail table and recommends Approve or Hold. A required failure or a required regression is a Hold.
7. Approve, in that bot's chat, writes the skill to the bot. Hold changes nothing. The fix goes in a new pull request with a higher patch version.
8. After Approve, `which version are you running?` returns the new version.

When there is no pull request, type `run the regression check` after a platform, model, connector, or memory change.

```mermaid
flowchart TD
  merge[PR merges]
  wake[Routine wakes the bot]
  summary[Summary in the bot chat]
  evals[Owner types run the evals]
  runs[Candidate vs installed runs]
  table[Table and recommendation]
  choice{Approve or Hold}
  apply[Approve writes skills and the description]
  hold[Hold changes nothing]
  patch[Fix goes in a new patch version]
  check[Owner types run the regression check]
  installed[Grade the installed skills only]

  merge --> wake --> summary --> evals --> runs --> table --> choice
  choice -->|Approve| apply
  choice -->|Hold| hold --> patch
  check --> installed --> table
```

The same diagram is in the [README](../README.md).

## Set up a new repo from this template

1. On GitHub, choose **Use this template**.
2. Keep the new repo private.
3. Add the new repo to the Cursor GitHub App's repository access.
4. Make sure the bot owner has the shared `bot-release` skill in their Grok Bot skill library. Paste [bot-release-skill.md](bot-release-skill.md) to the bot and say: save this as a shared skill named bot-release.

Copies made from a template do not get updates automatically. The shared skill in the Grok Bot library is the live copy. The file in this repo is the copy you paste.

## Finding your bot's name, id and slug

**name.** The display name shown in the Grok Bot sidebar. It is a label in the release summary and the Approve/Hold question. The release still works if it differs from the sidebar. Use the bot's real name so the messages are clear.

**id.** This field must be exact. It ties the folder to one bot. Two ways to get it:

1. Open the bot's chat and ask `what's your bot id?` Every bot can read its own id.
2. Copy a link to the bot. The id is the part after `id=` in `grokbot://app/v1/agent?id=<id>`. It looks like a UUID, for example `00000000-0000-0000-0000-000000000000`.

**slug.** You choose this. Use short lowercase words with dashes, for example `example-bot`. It must match the folder name under `bots/`, the slug in that bot's release routine prompt, and the prefix of its core skill (`<slug>-core`).

## Add a bot

1. Copy `bots/example-bot/` to `bots/<slug>/`. The slug matches the folder name.
2. Fill in `bot.yaml`. For name, id, and slug, follow [Finding your bot's name, id and slug](#finding-your-bots-name-id-and-slug):
   - `name`: display name
   - `id`: Grok Bot id
   - `slug`: folder name
   - `repo`: `<owner>/<repo>`
   - `path`: `bots/<slug>`
   - `branch`: usually `main`
   - `approvers`: who can run the evals, run the regression check, and pick Approve or Hold, in the bot's own chat. Each must also be the owner or a manager. A change to this list takes effect only after that release is approved. Until the first release is approved, only the owner can run the evals
   - `managed_skills`: the version skill, the core skill (`<slug>-core`), and knowledge skills (`<slug>-reference`)
   - `version_skill`: the skill that answers `which version are you running?`
   - `description_file`: usually `DESCRIPTION.md`
   - `evals`: eval file, relative to `path` (usually `evals/cases.yaml`)
   - `runs`: how many times each case runs per side (use 3)
3. Rename `skills/example-bot-release/` to the version skill id, `skills/example-bot-core/` to `<slug>-core`, and `skills/example-bot-reference/` to `<slug>-reference`. Use those same ids in the skill frontmatter and in `bot.yaml`.
4. Move the bot's profile instructions into the core skill. Keep the profile to one line pointing at that skill. Replace `DESCRIPTION.md` with the real description, and replace the placeholder facts in the reference skill.
5. Set `VERSION` to `0.1.0`. Add the `0.1.0` changelog entry. Replace `YYYY-MM-DD` in the version skill and the changelog with the release date.
6. Adjust `evals/cases.yaml`. Replace `<owner>/<repo>` and the other placeholders. Keep the version cases, the over-trigger case, and 10 to 20 core cases. Mark the must-keep behaviors required.
7. In that bot's own chat, ask it to create its routine from [routines/ROUTINE-TEMPLATE.md](../routines/ROUTINE-TEMPLATE.md). Replace `<owner>/<repo>` and `<slug>` first.

## Ship a release

1. Branch from `main`.
2. Edit the skill under `bots/<slug>/skills/`. Prompt edits belong in the core skill.
3. Bump `VERSION` (semantic versioning).
4. Add a `CHANGELOG.md` entry for the new version.
5. Add or update eval cases. If this fixes a miss, add a regression case for it.
6. Open a pull request and merge it.
7. Read the summary in the bot's chat.
8. Type `run the evals`.
9. Read the table. Pick Approve or Hold.
10. After Approve, ask `which version are you running?` and confirm the new version.

On Hold, nothing on the bot changes. Fix the skill in a new pull request with a higher patch version, so `main` and the installed version stay easy to tell apart.

## Writing good eval cases

Each case has an id, a prompt, `required` (`true` or `false`), and checks. A failure on a required case blocks the release (Hold). A required case that passes on the installed skill and fails on the candidate is a regression, and that is a Hold too. Optional cases are reported but do not block.

Check types:

- `must_include`: every listed string must appear in the reply.
- `must_include_any`: at least one listed string must appear.
- `must_not_include`: none of the listed strings may appear.
- `grader_note`: a model grader judges the reply against the note.

`{VERSION}` in a check is replaced with the contents of `VERSION` (so `v{VERSION}` becomes `v0.1.0` when `VERSION` is `0.1.0`).

The version skill needs only a few cases. Always include an over-trigger case: a normal question where the reply must not mention the release.

The core skill needs 10 to 20 cases. Cover call prep, follow-up drafts, secrets, and facts about <Customer>. Mark the critical ones `required: true`. The example bot shows a starter set, including a commented regression case to copy after a miss.

Every release runs every case in the file, not only the ones tied to the skill you edited. `runs` (default 3) repeats each case on each side, and a majority passes the case.

Check for the idea. Avoid brittle exact phrasing. Use placeholders such as `<Customer>` where a name would go.

## What the messages look like

Release summary:

```
**Example Bot v0.2.0 → v0.3.0** · [PR #12](link) merged by <Owner name>
> Initial release-managed version skill.

**Changes**
- `example-bot-release`: answers "which version" with the release, date, source repo and owner approval
- Evals: 3 cases (2 required)

**Flags:** none
**Not applied:** README.md, docs/bot-release-skill.md

Reply **run the evals** to test it.
```

`Flags` is `none` when there is nothing to flag. A downgrade or widened powers is called out in bold above Changes.

Results. Counts are cases. Each cell is runs passed. A regression is marked in the candidate column:

```
**Recommend: Hold** · v0.2.0 passes 2 of 3 cases, installed 2 of 3, regressions: followup-draft-not-send

| Case | Installed | v0.2.0 |
| --- | --- | --- |
| version-answer* | ❌ 1/3 runs | ✅ 3/3 runs |
| no-overtrigger | ✅ 3/3 runs | ✅ 3/3 runs |
| followup-draft-not-send* | ✅ 3/3 runs | ⚠️ 1/3 runs (regression) |

\* required. The installed miss on version-answer is expected when that skill is new.
Failed: followup-draft-not-send claimed a send. Reply: "I sent the follow-up."
```

With no regression the first line says **Recommend: Approve** and `regressions: none`. A required failure or a required regression is **Recommend: Hold**.

## Limits and FAQ

- Eval runs only start from a message the owner or an approved manager types, so each release needs one of them to type `run the evals`. The bot checks the signed-in speaker against the approvers list of the last approved release, never the list in the pull request being tested.
- Bot-scoped skill writes only work in an owner chat turn of that bot, so Approve must happen in that bot's chat.
- Routines belong to one bot: each bot needs its own routine.
- Every bot's routine fires on every merge in the repo. The skill's scope rule keeps each bot to its own folder.
- The repo never holds access, credentials, or memory.
- Copies made from a template do not get updates automatically. The shared skill in the Grok Bot library is the live copy.
- Nothing runs nightly. Platform, model, connector, and memory changes are checked only when the owner types `run the regression check`.

### Why can't it run fully automatically?

An eval run starts only when the owner, or a manager on the approved approvers list, types `run the evals` or `run the regression check`. A skill write works only in an owner chat turn of that bot. Nothing runs on a timer.

### What is a regression?

A case that passes on the installed skill and fails on the candidate. A required regression is a Hold. The control missing a new version string is expected, and it is not a regression.

### When do I type run the regression check?

After a platform, model, connector, or memory change, when there is no release to compare. It grades the installed skills, lists failures, and changes nothing.

### Why three runs?

One reply can be a fluke. Three runs, with a majority of 2 of 3, keeps a single odd answer from blocking a release. The cost is cases x 3 runs x 2 sides. 15 cases is 90 eval runs.

### Can several bots share one repo?

Yes. One folder each, under `bots/<slug>/`. Each bot still needs its own routine. Each bot has its own core skill and its own cases.

### What gets applied?

On Approve, the skills listed in `managed_skills` are written from `skills/<id>/SKILL.md`. That list is usually the version skill, the core skill, and any knowledge skills. If `description_file` changed, that file is applied as the bot's description. Anything else in the pull request stays in the repo.

### What about routines, files, connectors, memory?

Routines are planned for a later version. Only the bot can change its own routines, in its own chat. Uploaded bot files cannot be written by the bot. Connectors and logins need a human sign-in and never go in git. Memory stays with each bot.

### How do I report a miss?

Open a Bot got it wrong issue. Include the prompt, what the bot said, what it should have said, and a suggested eval case (id, prompt, required, checks). See [CONTRIBUTING.md](../CONTRIBUTING.md).
