# User guide

How an owner puts a Grok Bot under release management with this template.

## Why this matters

Bots change by prompt edits. Those edits have no history and no review. This gives each bot a version, a changelog, a reviewable pull request, and an explicit human approval.

- It leaves an audit trail: the pull request, the changelog, and the approval in the bot's chat.
- It is safe for shared and team bots. On a shared bot, the owner or a manager approves, in that bot's chat.
- The same process works across many bots.
- Copy this template and follow the steps below.

## Knowledge skills

A knowledge skill holds facts, not steps. The core skill is how the bot works. A knowledge skill is what the bot should know: product notes, links, a glossary.

Keep them separate so you can update facts without touching the instructions. The diff stays small.

Name the main one `<slug>-reference`. A bot can have several. Each one must be listed in `managed_skills`, or it is not applied.

## Bot description

`DESCRIPTION.md` is the bot's description. On Approve it is applied with the bot's own profile update. Description only. Name, title, avatar, and settings stay as they are.

A description change is called out in the summary.

## How it works

1. A pull request that changes `bots/<slug>/` merges.
2. That bot's GitHub pr-merged routine wakes the bot.
3. The bot posts a short release summary and any flags in its own chat.
4. The owner picks Approve or Hold in that chat.
5. Approve writes the managed skills and, if it changed, the description. Hold changes nothing. The fix goes in a new pull request with a higher patch version.
6. After Approve, `which version are you running?` returns the new version.

```mermaid
flowchart TD
  merge[PR merges]
  wake[Routine wakes the bot]
  summary[Summary and flags in the bot chat]
  choice{Approve or Hold}
  apply[Approve writes skills and the description]
  hold[Hold changes nothing]
  patch[Fix goes in a new patch version]

  merge --> wake --> summary --> choice
  choice -->|Approve| apply
  choice -->|Hold| hold --> patch
```

The same diagram is in the [README](../README.md).

## Set up a new repo from this template

1. On GitHub, choose **Use this template**.
2. Keep the new repo private.
3. Add the new repo to the Cursor GitHub App's repository access.
4. Make sure the bot owner has the shared `bot-release` skill in their Grok Bot skill library. Paste [bot-release-skill.md](bot-release-skill.md) to the bot and say: save this as a shared skill named bot-release.
5. Add each bot from its own chat. See [Add a bot](#add-a-bot).

Copies made from a template do not get updates automatically. The shared skill in the Grok Bot library is the live copy. The file in this repo is the copy you paste.

## Add a bot

In that bot's own chat, send:

```text
initialize bot-release for <owner>/<repo>
```

The bot reads its name, id, description, and bot-scoped skills. It opens a pull request that adds `bots/<slug>/`, and it creates the pr-merged routine in that chat. Merge the pull request. The bot posts the `v0.1.0 (first release)` summary. Pick Approve or Hold.

The slug is the bot's name in lowercase kebab-case. Add `slug <slug>` in the same message to choose the folder name. Branch defaults to `main`. Approvers default to you.

Init runs only in an owner chat turn of that bot. It stops if `bots/<slug>/` is already on that branch.

Initialized bots include a Git-only change rule in `<slug>-core`. The bot does not edit its description or bot-scoped skills in chat. When you ask it to change its instructions, format, or behavior, it opens a pull request so the update goes through merge and Approve.

## Set up a bot by hand

Use this when you want to write the folder yourself.

1. Copy `bots/example-bot/` to `bots/<slug>/`. The slug matches the folder name.
2. Fill in `bot.yaml`: name, id, slug, repo, path, branch, approvers, managed_skills, version_skill, and description_file. For name, id, and slug, follow [Finding your bot's name, id and slug](#finding-your-bots-name-id-and-slug).
3. Rename the skill folders to `<slug>-release`, `<slug>-core`, and `<slug>-reference`. Use those same ids in the skill frontmatter and in `managed_skills`.
4. Move the profile instructions into the core skill, and keep the profile to one line pointing at that skill. Replace `DESCRIPTION.md` with the real description, and replace the placeholder facts in the reference skill.
5. Set `VERSION` to `0.1.0`. Add the `0.1.0` changelog entry. Replace `YYYY-MM-DD` in the version skill and the changelog with the release date.
6. In that bot's own chat, paste the routine line from [routines/ROUTINE-TEMPLATE.md](../routines/ROUTINE-TEMPLATE.md).

## Finding your bot's name, id and slug

Init reads these from the bot. Use this section only for a manual setup.

**name.** The display name shown in the Grok Bot sidebar. It is a label in the release summary and the Approve/Hold question. The release still works if it differs from the sidebar. Use the bot's real name so the messages are clear.

**id.** This field must be exact. It ties the folder to one bot. Two ways to get it:

1. Open the bot's chat and ask `what's your bot id?` Every bot can read its own id.
2. Copy a link to the bot. The id is the part after `id=` in `grokbot://app/v1/agent?id=<id>`. It looks like a UUID, for example `00000000-0000-0000-0000-000000000000`.

**slug.** You choose this. Use short lowercase words with dashes, for example `example-bot`. It must match the folder name under `bots/`, the slug in that bot's release routine prompt, and the prefix of its core skill (`<slug>-core`).

## Ship a release

1. Branch from `main`.
2. Edit the skill under `bots/<slug>/skills/`. Prompt edits belong in the core skill.
3. Bump `VERSION` (semantic versioning).
4. Add a `CHANGELOG.md` entry for the new version.
5. Open a pull request and merge it.
6. Read the summary and flags in the bot's chat.
7. Pick Approve or Hold.
8. After Approve, ask `which version are you running?` and confirm the new version.

On Hold, nothing on the bot changes. Fix the skill in a new pull request with a higher patch version, so `main` and the installed version stay easy to tell apart.

## What the messages look like

Release summary:

```
**Example Bot v0.2.0 → v0.3.0** · [PR #12](link) merged by <Owner name>
> Initial release-managed version skill.

**Changes**
- `example-bot-release`: answers "which version" with the release, date, source repo and owner approval

**Flags:** none
**Not applied:** README.md, docs/bot-release-skill.md
```

`Flags` is `none` when there is nothing to flag. A downgrade or widened powers is called out in bold above Changes.

The bot then asks `Release Example Bot v0.3.0?` with **Approve release v0.3.0** and **Hold v0.3.0**.

## Limits and FAQ

- Init and bot-scoped skill writes only work in an owner chat turn of that bot, so the init message and Approve both happen in that bot's chat.
- Routines belong to one bot: each bot needs its own routine.
- Every bot's routine fires on every merge in the repo. The skill's scope rule keeps each bot to its own folder.
- The repo never holds access, credentials, or memory.
- Copies made from a template do not get updates automatically. The shared skill in the Grok Bot library is the live copy.

### Why can't it apply on its own?

A skill write works only in an owner chat turn of that bot. The routine posts the summary. The approver picks Approve or Hold.

### Can several bots share one repo?

Yes. One folder each, under `bots/<slug>/`. Each bot still needs its own routine. Each bot has its own core skill.

### What gets applied?

On Approve, the skills listed in `managed_skills` are written from `skills/<id>/SKILL.md`. That list is usually the version skill, the core skill, and any knowledge skills. If `description_file` changed, that file is applied as the bot's description. Anything else in the pull request stays in the repo.

### What about routines, files, connectors, memory?

Init creates the release routine in the bot's chat. Only that bot can change its routines. Other routines are not stored in the repo. Uploaded bot files cannot be written by the bot. Connectors and logins need a human sign-in and never go in git. Memory stays with each bot.

### How do I report a miss?

Open a bug report. Include the prompt, what the bot said, and what it should have said. See [CONTRIBUTING.md](../CONTRIBUTING.md).
