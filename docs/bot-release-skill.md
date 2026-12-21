---
name: bot-release
description: "Use when a GitHub pr-merged routine wake fires for a bot release repo (bots/<slug>/ layout with bot.yaml), when the owner says approve or hold for a bot release, or when the owner asks to initialize bot-release for a bot, for example 'initialize bot-release for <owner>/<repo>'."
---
# Bot release

One procedure for every bot whose setup lives in a release repo. Each bot runs it from its own routine and its own chat. Everything bot-specific comes from `bots/<slug>/bot.yaml`. An owner can also start it in the bot's chat to put that bot under release management.

## Inputs

- **repo** and **slug**, given by the bot's routine prompt (for example `<owner>/<repo>`, `example-bot`). For init, the owner message supplies `<owner>/<repo>`, and the slug is derived or given.
- **bot.yaml** at `bots/<slug>/bot.yaml`: bot name and id, path, branch, approvers, managed_skills (usually the version skill, a `<slug>-core` skill with the bot's working instructions, and optional knowledge skills like `<slug>-reference` that hold facts the bot needs), version_skill, description_file (optional, usually `DESCRIPTION.md`).
- Release wakes (Parts 1-3) read GitHub only through the cursor-github connector. They never create branches, commits, tags, or pull requests.
- Part 0 opens the init pull request by launching a Cloud Agent on the repo. It does not clone the repo, does not push to `main`, and never creates or modifies GitHub PATs.

## Part 0. Initialize a bot

Run this only in an owner chat turn of this bot. Never run it from a routine, a wake, or a resume. On a shared bot, only the owner or a manager can start it. Do not apply skills or change the description in this turn.

1. Require `<owner>/<repo>` in the owner's message. If it is missing, ask for it and stop. Do not guess a repo.
2. Slug: if the owner gives one (including `slug <slug>` in the same message), use it. Otherwise derive it from this bot's name: lowercase, turn spaces and underscores into hyphens, drop every other character, collapse repeated hyphens, and trim hyphens. If that is empty, ask for a slug and stop.
3. Branch defaults to `main`. Approvers default to the owner. A `branch <branch>` in the same message, or an approver the owner names there, overrides that default.
4. Read this bot's name, agent id, and current description from its profile (`profile.json` or the agent profile). List every bot-scoped skill on this bot and read its full text (the skills `UpdateSkill` writes with scope bot). Keep those bodies verbatim so the first Approve does not drop them.
5. Through cursor-github, read-only, check whether `bots/<slug>/` already exists on `branch` (default `main`). Use `getFileContents` on `bots/<slug>/bot.yaml`, or the tree for `bots/<slug>/`. A not-found result means the path is free. If it exists, stop and ask which slug to use. Do not overwrite it. Any other error is not proof the folder is free: report it and stop. If the repo is not reachable, say it must be on the Cursor GitHub App's repository access, and stop. Never create or modify a GitHub PAT.
6. Launch a Cloud Agent on `https://github.com/<owner>/<repo>`. Do not clone the repo. Do not push to `main` or to `branch`. The agent opens a pull request against `branch` (against `main` unless the owner named another branch) and does not change anything outside `bots/<slug>/`. Do not delete `bots/example-bot/`. Tell the agent to model `bots/<slug>/` on `bots/example-bot/` in that repo, without copying the example's sample product, placeholder customer, or sample links:
   - `bot.yaml`: this bot's real name and id, slug, `repo`, `path: bots/<slug>`, `branch`, approvers set to the owner, `description_file: DESCRIPTION.md`, `version_skill: <slug>-release`, and `managed_skills` listing `<slug>-release`, `<slug>-core`, and every existing bot-scoped skill id. Same fields and comment style as the example. No extra knowledge skill unless that skill already exists on the bot.
   - `DESCRIPTION.md`: the current description only. If the description is empty, write the bot's name and say so in the reply so the owner can edit it before merging.
   - `VERSION`: `0.1.0`.
   - `CHANGELOG.md`: an initial `0.1.0` entry dated today (`YYYY-MM-DD`): initial release-managed version.
   - `skills/<slug>-core/SKILL.md`: always include a **Source control rule**, with the real `<owner>/<repo>` and `<slug>` filled in. It says this bot's description and bot-scoped skills are managed in Git at `<owner>/<repo>` under `bots/<slug>/`. It says never edit the profile description or bot-scoped skills directly in chat, except during a `bot-release` Approve. It says when the owner asks to change instructions, format, or behavior, launch a Cloud Agent on `https://github.com/<owner>/<repo>` to open a pull request updating `bots/<slug>/` with a `VERSION` bump and a `CHANGELOG.md` entry, so the change goes through the normal merge and Approve flow. If `<slug>-core` already exists as a bot-scoped skill, keep its existing body verbatim and append that section if it does not already have one. Otherwise write a short core skill named for this bot, with its role taken from the description, and include the section. No sample customer.
   - `skills/<slug>-release/SKILL.md` at `0.1.0`: if that id already exists, copy its body verbatim and say so in the reply. Otherwise match the example version skill, with this bot's name, `v0.1.0`, today's date, latest change "Initial release-managed version.", and source `<owner>/<repo>`, path `bots/<slug>`.
   - `skills/<id>/SKILL.md` for every other existing bot-scoped skill: the exact current body, and that id in `managed_skills`.
   - No em-dashes. No secrets. Pull request title: `Add <slug> release scaffold (v0.1.0)`.
7. As soon as the agent is launched, and before the pull request merges, create this bot's perpetual routine if one for this repo and slug is not already delivering to this chat. It delivers to this chat. Trigger: `{"type":"github","repo":"<owner>/<repo>","events":["pr-merged"]}`. Prompt: `A PR was merged in <owner>/<repo>. Follow the bot-release skill for repo <owner>/<repo>, slug <slug>. Read bots/<slug>/bot.yaml at the merge commit. If the merge does not touch bots/<slug>/, end quietly without waking anyone.`
8. Wait until the Cloud Agent reports the pull request URL. Reply with that link. Confirm the routine is active, and that merging the pull request runs the first release check: this bot posts `v0.1.0 (first release)` and the Approve/Hold question. Profile instructions stay where they are. Say that they can move into `<slug>-core` in a later pull request. If the agent fails, say the scaffold pull request was not opened. If routine creation fails, give the owner this paste line, with `<owner>/<repo>` and `<slug>` filled in: `Create a perpetual routine that delivers to this chat. Trigger: {"type":"github","repo":"<owner>/<repo>","events":["pr-merged"]}. Prompt: A PR was merged in <owner>/<repo>. Follow the bot-release skill for repo <owner>/<repo>, slug <slug>. Read bots/<slug>/bot.yaml at the merge commit. If the merge does not touch bots/<slug>/, end quietly without waking anyone.`

## Part 1. Routine wake: build the summary (background)

1. From the pr-merged event, take the PR number and the merge commit SHA. Ignore merges into any branch other than bot.yaml `branch`.
2. List the PR's changed files (listPullRequestFiles). **Scope:** keep only paths under `bots/<slug>/`. If none, end quietly. Do not wake the parent, do not message anyone. Another bot's release is not yours.
3. Read at the merge SHA (getFileContents with ref): `bot.yaml`, `VERSION`, `CHANGELOG.md`, every `skills/<id>/SKILL.md` for ids in managed_skills, and the description_file if set.
4. Read the parent version: same files at the PR's base SHA (or the merge commit's first parent). If `bots/<slug>/` did not exist at that SHA, this is a first release: there is no old version. Do not end quietly. Still compare each skill and the description to what this bot has installed now. A copied skill or a description that matches the bot is not a change.
5. **End quietly** if this is not a first release, nothing under `skills/` or the description_file changed, and VERSION did not change (for example a README-only edit inside the folder).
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

- Nothing is applied without the approver's explicit Approve. Part 0 only opens the scaffold pull request and creates the routine.
- Access, credentials and memory never come from the repo.
- Short, plain messages. No em-dashes.
