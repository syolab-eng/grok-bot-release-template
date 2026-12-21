---
name: bot-release
description: Use when a GitHub pr-merged routine wake fires for a bot release repo (bots/<slug>/ layout with bot.yaml), or when the owner says "approve" or "hold" for a bot release.
---
# Bot release

One procedure for every bot whose setup lives in a release repo. Each bot runs it from its own routine and its own chat. Everything bot-specific comes from `bots/<slug>/bot.yaml`.

## Inputs

- **repo** and **slug**, given by the bot's routine prompt (for example `<owner>/<repo>`, `example-bot`).
- **bot.yaml** at `bots/<slug>/bot.yaml`: bot name and id, path, branch, approvers, managed_skills (usually the version skill, a `<slug>-core` skill with the bot's working instructions, and optional knowledge skills like `<slug>-reference` that hold facts the bot needs), version_skill, description_file (optional, usually `DESCRIPTION.md`).
- All GitHub reads use the cursor-github connector, read-only. Never create branches, commits, tags or PRs from this skill. Never create or modify GitHub PATs.

## Part 1. Routine wake: build the summary (background)

1. From the pr-merged event, take the PR number and the merge commit SHA. Ignore merges into any branch other than bot.yaml `branch`.
2. List the PR's changed files (listPullRequestFiles). **Scope:** keep only paths under `bots/<slug>/`. If none, end quietly. Do not wake the parent, do not message anyone. Another bot's release is not yours.
3. Read at the merge SHA (getFileContents with ref): `bot.yaml`, `VERSION`, `CHANGELOG.md`, every `skills/<id>/SKILL.md` for ids in managed_skills, and the description_file if set.
4. Read the parent version: same files at the PR's base SHA (or the merge commit's first parent).
5. **End quietly** if nothing under `skills/` or the description_file changed and VERSION did not change (for example a README-only edit inside the folder).
6. Build the summary:
   - Bot name, PR number and title, merge SHA (short), who merged.
   - Version: old to new, and the matching CHANGELOG entry (quote it).
   - File by file: for each managed skill, what changed against the skill the bot has installed now (added, removed or reworded rules, in plain words).
   - Flags, each one line, only when true:
     - **No version bump:** a managed skill or the description changed but VERSION did not.
     - **No changelog entry:** no CHANGELOG section for the new VERSION.
     - **Downgrade:** new VERSION is lower than the old one.
     - **Widened powers:** a skill now sends, posts, deletes, buys, shares, or uses new tools or connectors that the installed one did not.
     - **Unmanaged skill:** a `skills/<id>/` folder whose id is not in managed_skills (it will not be applied).
     - **bot.yaml changed:** quote the change, since it changes what gets applied.
     - **Description changed:** the description_file differs from the bot's current description. Summarize the difference in one line.
7. Wake the parent (WakeParent) with: the summary, the exact new SKILL.md text for each changed managed skill, the exact description_file text if it changed, and the new VERSION. Then end.

## Part 2. Parent: show the summary and ask

1. Send the summary in exactly this shape, nothing more (about 6 lines). Leave out any line that has nothing to say, except Flags.

   ```
   **<Bot name> v<old> → v<new>** · [PR #<n>](<url>) merged by <name>
   > <CHANGELOG entry for the new version, one line>

   **Changes**
   - `<skill id>`: <what it now does differently, one plain line>
   - Description: <what changed, one plain line>  (only if it changed)

   **Flags:** none  (or a comma list: no version bump, no changelog, downgrade, widened powers, unmanaged skill, bot.yaml changed, description changed)
   **Not applied:** <changed files outside bots/<slug>/, comma list>
   ```

   For a first release write `v<new> (first release)` instead of `v<old> → v<new>`. Put widened powers or a downgrade on its own bold line above Changes. No narrative paragraphs.
2. Do not apply anything yet.
3. Ask with a widget: "Release <bot name> v<new>?" with options **Approve release v<new>** and **Hold v<new>**.

## Part 3. Apply or hold

1. **Apply only on Approve, in an owner chat turn of this bot.** Bot-scoped skill writes do not work from a routine, a wake or a resume. On a shared bot only the owner or a manager can approve.
2. On Approve: write each changed managed skill to this bot with UpdateSkill, scope bot, using the exact SKILL.md text from the merge commit. Never write skills outside managed_skills. The version skill (bot.yaml version_skill) must end up with the new Current release, date and Latest change lines.
3. If the description_file changed, set this bot's description with UpdateProfile to its exact text (description only; never change name, title, avatar or settings).
4. Confirm by answering "which version are you running?" from the new version skill.
5. On Hold: change nothing. Say the fix goes in a new PR with a higher patch version (for example vY.1), so main and the installed version do not get confused.

## Rules

- Nothing is applied without the approver's explicit Approve.
- Access, credentials and memory never come from the repo.
- Short, plain messages. No em-dashes.
