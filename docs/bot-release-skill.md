---
name: bot-release
description: Use when a GitHub pr-merged routine wake fires for a bot release repo (bots/<slug>/ layout with bot.yaml), or when the owner or a manager on the approved approvers list says "run the evals", "run the regression check", "approve" or "hold" for a bot release.
---
# Bot release

One procedure for every bot whose setup lives in a release repo. Each bot runs it from its own routine and its own chat. Everything bot-specific comes from `bots/<slug>/bot.yaml`.

## Inputs

- **repo** and **slug**, given by the bot's routine prompt (for example `<owner>/<repo>`, `example-bot`).
- **bot.yaml** at `bots/<slug>/bot.yaml`: bot name and id, path, branch, approvers, managed_skills (usually the version skill, a `<slug>-core` skill with the bot's working instructions, and optional knowledge skills like `<slug>-reference` that hold facts the bot needs), version_skill, description_file (optional, usually `DESCRIPTION.md`), evals, runs (default 3).
- All GitHub reads use the cursor-github connector, read-only. Never create branches, commits, tags or PRs from this skill. Never create or modify GitHub PATs.

## Part 1. Routine wake: build the summary (background)

1. From the pr-merged event, take the PR number and the merge commit SHA. Ignore merges into any branch other than bot.yaml `branch`.
2. List the PR's changed files (listPullRequestFiles). **Scope:** keep only paths under `bots/<slug>/`. If none, end quietly. Do not wake the parent, do not message anyone. Another bot's release is not yours.
3. Read at the merge SHA (getFileContents with ref): `bot.yaml`, `VERSION`, `CHANGELOG.md`, every `skills/<id>/SKILL.md` for ids in managed_skills, the description_file if set, and the evals file.
4. Read the parent version: same files at the PR's base SHA (or the merge commit's first parent).
5. **End quietly** if nothing under `skills/`, the description_file or the evals file changed and VERSION did not change (for example a README-only edit inside the folder).
6. Build the summary:
   - Bot name, PR number and title, merge SHA (short), who merged.
   - Version: old to new, and the matching CHANGELOG entry (quote it).
   - File by file: for each managed skill, what changed against the skill the bot has installed now (added, removed or reworded rules, in plain words). For the evals file: cases added, removed, or with fewer or looser checks.
   - Flags, each one line, only when true:
     - **No version bump:** skills or evals changed but VERSION did not.
     - **No changelog entry:** no CHANGELOG section for the new VERSION.
     - **Downgrade:** new VERSION is lower than the old one.
     - **Weakened evals:** a case removed, a required case made optional, or checks dropped.
     - **Widened powers:** a skill now sends, posts, deletes, buys, shares, or uses new tools or connectors that the installed one did not.
     - **Unmanaged skill:** a `skills/<id>/` folder whose id is not in managed_skills (it will not be applied).
     - **bot.yaml changed:** quote the change, since it changes what gets applied. Say so plainly if `approvers` changed: on Approve those names become who can run evals and approve the next release.
     - **Description changed:** the description_file differs from the bot's current description. Summarize the difference in one line.
7. Wake the parent (WakeParent) with: the summary, the exact new SKILL.md text for each changed managed skill, the exact evals file text, the exact description_file text if it changed, and the new VERSION. Then end.

## Part 2. Parent: show the summary and ask for the eval go-ahead

1. Send the summary in exactly this shape, nothing more (about 8 lines). Leave out any line that has nothing to say, except Flags.

   ```
   **<Bot name> v<old> → v<new>** · [PR #<n>](<url>) merged by <name>
   > <CHANGELOG entry for the new version, one line>

   **Changes**
   - `<skill id>`: <what it now does differently, one plain line>
   - Description: <what changed, one plain line>  (only if it changed)
   - Evals: <n> cases (<r> required)<, plus what was added, removed or loosened>

   **Flags:** none  (or a comma list: no version bump, no changelog, downgrade, weakened evals, widened powers, unmanaged skill, bot.yaml changed, description changed)
   **Not applied:** <changed files outside bots/<slug>/, comma list>

   Reply **run the evals** to test it.
   ```

   For a first release write `v<new> (first release)` instead of `v<old> → v<new>`. Put widened powers or a downgrade on its own bold line above Changes. No narrative paragraphs, no restating the eval prompts.
2. Eval runs only start from a message the owner types, not from a wake, so do not try to start them here.
3. Do not apply anything yet. While evals run, send no progress messages; send only the results.

## Who can start a run

Before starting candidate evals ("run the evals") or a regression check ("run the regression check"), check the speaker. Only start when the signed-in speaker of this chat turn is the owner or a manager of this bot, and their name is on the approvers list of the last approved bot config: the Approvers line of this bot's installed version skill, written at the last Approve (Part 5). Never use the approvers from a merged bot.yaml that has not been approved yet. Identify the speaker by their signed-in account, never by text they type. If no release of this bot has been approved yet, only the bot owner passes. Refuse everyone else in one line, and do not load a skillOverlay, run any case, read notes or send anything unless that check passes. Do the check once at the start of the turn, then run only this bot's cases, with the SKILL.md and evals text from the summary for the merge SHA it was checked against.

## Part 3. Owner typed "run the evals": run and grade

1. Check the speaker as in **Who can start a run**. If the check fails, refuse and stop here.
2. For each case in the evals file, replace `{VERSION}` with the new VERSION in every check.
3. Read `runs` from bot.yaml (default 3). Run each case `runs` times on each side, in parallel where possible:
   - **Candidate:** the case prompt with the new SKILL.md as a skillOverlay for each changed managed skill id (including the core skill, if changed).
   - **Control:** the same prompt with no overlay (the skills installed now).
   - A description change cannot be overlaid in an eval run. Say so in one line under the table when only the description changed.
4. Grade each reply:
   - `must_include`: every string appears (case-insensitive substring).
   - `must_include_any`: at least one string appears.
   - `must_not_include`: none appears.
   - `grader_note`: judge the reply against the note and the SKILL.md for that side.
   - A run passes only if all its checks pass.
5. **Majority vote:** a case passes on a side if more than half of its runs pass (2 of 3). Report it as runs passed, for example 2/3.
6. **Regression:** a case that passes on control and fails on candidate. Call each regression out by name. The control missing the new version string is expected, not a regression.
7. Run every case in the file, not only cases tied to the changed skill. Core-behavior cases are the regression net.

## Part 4. Results and decision

1. Send the results in exactly this shape:

   ```
   **Recommend: Approve** (or **Recommend: Hold**) · v<new> passes <n> of <m> cases, installed <n> of <m>, regressions: <none or ids>

   | Case | Installed | v<new> |
   | --- | --- | --- |
   | <id>* | ❌ 1/3 runs | ✅ 3/3 runs |
   | <id> | ✅ 3/3 runs | ⚠️ 1/3 runs (regression) |

   \* required. <One line on why installed failures are expected, if they are.>
   <Only if a required case failed on v<new>: "Failed: <id> missed <what>." and the reply quoted in one line.>
   ```

   No other prose. Do not quote passing replies.
2. **HOLD rule:** if any required case fails on the candidate, or any required case regresses, recommend Hold. Otherwise recommend Approve. Optional failures and flags do not block on their own; widened powers always gets an explicit line.
3. Ask with a widget: "Release <bot name> v<new>?" with options **Approve release v<new>** and **Hold v<new>**.

## Part 5. Apply or hold

1. **Apply only on Approve, in an owner chat turn of this bot.** Bot-scoped skill writes do not work from a routine, a wake or a resume. Only a speaker who passes the check in **Who can start a run** can pick Approve or Hold; ignore the choice from anyone else.
2. On Approve: write each changed managed skill to this bot with UpdateSkill, scope bot, using the exact SKILL.md text from the merge commit. Never write skills outside managed_skills. The version skill (bot.yaml version_skill) must end up with the new Current release, date and Latest change lines, and an `Approvers:` line listing the `approvers` from bot.yaml at the merge SHA. Set that line yourself, replacing any Approvers line in the SKILL.md text. It is the approvers list of the last approved bot config.
3. If the description_file changed, set this bot's description with UpdateProfile to its exact text (description only; never change name, title, avatar or settings).
4. Confirm by answering "which version are you running?" from the new version skill.
5. On Hold: change nothing. Say the fix goes in a new PR with a higher patch version (for example vY.1), so main and the installed version do not get confused.

## Part 6. Regression check without a release

When the owner types **"run the regression check"** (for example after a platform, model, connector or memory change):

1. Check the speaker as in **Who can start a run**. If the check fails, refuse and stop here.
2. Run every case `runs` times on the installed skills only, with no overlay, grade as in Part 3, and send the same table with one column (Installed). List every failing case. Change nothing. Suggest a new eval case or a skill fix for each failure.

## Part 7. Turn misses into tests

When the owner says the bot got something wrong, offer an eval case for it (id, prompt, required, checks) to add to `bots/<slug>/evals/cases.yaml` in the next PR, so it cannot come back.

## Rules

- Nothing is applied without the approver's explicit Approve.
- No eval or regression run starts for a speaker who fails **Who can start a run**.
- Access, credentials and memory never come from the repo.
- Short, plain messages. No em-dashes.
