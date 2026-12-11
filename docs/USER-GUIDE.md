# User guide

How an owner puts a Grok Bot under release management with this template.

## Why this matters

Bots change by prompt edits. Those edits have no history, no review, and no test. This gives each bot a version, a changelog, a reviewable pull request, regression tests before anything is applied, and an explicit human approval.

- It catches regressions. A deliberately broken v0.3.0 was held before it reached the bot.
- It leaves an audit trail: the pull request, the changelog, and the approval in the bot's chat.
- It is safe for shared and team bots. On a shared bot, the owner or a manager approves, in that bot's chat.
- The same process works across many bots.
- It is easy for other solution architects to adopt: copy this template and follow the steps below.

## How it works

1. A pull request that changes `bots/<slug>/` merges.
2. That bot's GitHub pr-merged routine wakes the bot.
3. The bot posts a short release summary in its own chat.
4. The owner types `run the evals`.
5. The bot runs each eval case with the new skill (candidate) and without it (installed).
6. The bot shows a pass/fail table and recommends Approve or Hold. Any failed required case is a Hold.
7. Approve, in that bot's chat, writes the skill to the bot. Hold changes nothing. The fix goes in a new pull request with a higher patch version.
8. After Approve, `which version are you running?` returns the new version.

```mermaid
flowchart TD
  merge[PR merges]
  wake[Routine wakes the bot]
  summary[Summary in the bot chat]
  evals[Owner types run the evals]
  runs[Candidate vs installed runs]
  table[Table and recommendation]
  choice{Approve or Hold}
  apply[Approve writes the skill]
  hold[Hold changes nothing]
  patch[Fix goes in a new patch version]

  merge --> wake --> summary --> evals --> runs --> table --> choice
  choice -->|Approve| apply
  choice -->|Hold| hold --> patch
```

The same diagram is in the [README](../README.md).

## Set up a new repo from this template

1. On GitHub, choose **Use this template**.
2. Keep the new repo private.
3. Add the new repo to the Cursor GitHub App's repository access.
4. Make sure the bot owner has the shared `bot-release` skill in their Grok Bot skill library. Paste [bot-release-skill.md](bot-release-skill.md) to the bot and say: save this as a shared skill named bot-release.

Copies made from a template do not get updates automatically. The shared skill in the Grok Bot library is the live copy. The file in this repo is the copy you paste.

## Add a bot

1. Copy `bots/example-bot/` to `bots/<slug>/`. The slug matches the folder name.
2. Fill in `bot.yaml`:
   - `name`: display name
   - `id`: Grok Bot id
   - `slug`: folder name
   - `repo`: `owner/name` of this repo (`syolab-eng/<your-repo>` in the example)
   - `path`: `bots/<slug>`
   - `branch`: usually `main`
   - `approvers`: who picks Approve or Hold, in the bot's own chat
   - `managed_skills`: skill ids applied on Approve
   - `version_skill`: the skill that answers `which version are you running?`
   - `evals`: eval file, relative to `path` (usually `evals/cases.yaml`)
3. Rename `skills/example-bot-release/` to `skills/<skill-id>/`. Use that same id as the skill `name`, and in `managed_skills` and `version_skill`.
4. Set `VERSION` to `0.1.0`. Add the `0.1.0` changelog entry. Replace `YYYY-MM-DD` in the skill and the changelog with the release date.
5. Adjust `evals/cases.yaml`. Replace `<owner>/<repo>` with this repo. Keep an over-trigger case.
6. In that bot's own chat, ask it to create its routine from [routines/ROUTINE-TEMPLATE.md](../routines/ROUTINE-TEMPLATE.md). Replace `<owner>/<repo>` and `<slug>` first.

## Ship a release

1. Branch from `main`.
2. Edit the skill under `bots/<slug>/skills/`.
3. Bump `VERSION` (semantic versioning).
4. Add a `CHANGELOG.md` entry for the new version.
5. Add or update eval cases.
6. Open a pull request and merge it.
7. Read the summary in the bot's chat.
8. Type `run the evals`.
9. Read the table. Pick Approve or Hold.
10. After Approve, ask `which version are you running?` and confirm the new version.

On Hold, nothing on the bot changes. Fix the skill in a new pull request with a higher patch version, so `main` and the installed version stay easy to tell apart.

## Writing good eval cases

Each case has an id, a prompt, `required` (`true` or `false`), and checks. A failure on a required case blocks the release (Hold). Optional cases are reported but do not block.

Check types:

- `must_include`: every listed string must appear in the reply.
- `must_include_any`: at least one listed string must appear.
- `must_not_include`: none of the listed strings may appear.
- `grader_note`: a model grader judges the reply against the note.

`{VERSION}` in a check is replaced with the contents of `VERSION` (so `v{VERSION}` becomes `v0.1.0` when `VERSION` is `0.1.0`).

Always include an over-trigger case: a normal question where the reply must not mention the release. Keep 3 to 10 cases. Check for the idea. Avoid brittle exact phrasing.

## What the messages look like

Release summary:

```
**Account - MongoDB v0.1.0 (first release)** · [PR #3](link) merged by Sani
> Initial release-managed version skill.

**Changes**
- `account-mongodb-release`: answers "which version" with the release, date, source repo and owner approval
- Evals: 3 cases (2 required)

**Flags:** none
**Not applied:** README.md, docs/bot-release-skill.md

Reply **run the evals** to test it.
```

`Flags` is `none` when there is nothing to flag. A downgrade or widened powers is called out in bold above Changes.

Results:

```
**Recommend: Approve** · v0.1.0 passes 6 of 6 checks, installed 3 of 6

| Case | Installed | v0.1.0 |
| --- | --- | --- |
| version-answer* | ❌ 1/3 | ✅ 3/3 |
| latest-change* | ❌ 0/1 | ✅ 1/1 |
| no-overtrigger | ✅ 2/2 | ✅ 2/2 |

\* required. Installed failures are expected, since the bot had no version skill yet.
```

A required failure on the new version is **Recommend: Hold**, with the missed check and the reply quoted in one line.

## Limits and FAQ

- Eval runs only start from a message the owner types, so each release needs the owner to type `run the evals`.
- Bot-scoped skill writes only work in an owner chat turn of that bot, so Approve must happen in that bot's chat.
- Routines belong to one bot: each bot needs its own routine.
- Every bot's routine fires on every merge in the repo. The skill's scope rule keeps each bot to its own folder.
- The repo never holds access, credentials, or memory.
- Copies made from a template do not get updates automatically. The shared skill in the Grok Bot library is the live copy.

### Why can't it run fully automatically?

An eval run starts only when the owner types `run the evals`. A skill write works only in an owner chat turn of that bot. The owner types the go-ahead, reads the table, and approves in that chat.

### Can several bots share one repo?

Yes. One folder each, under `bots/<slug>/`. Each bot still needs its own routine.

### What gets applied?

Only the skills listed in `managed_skills`. On Approve, those skills are written from `skills/<id>/SKILL.md`. Anything else in the pull request stays in the repo.
