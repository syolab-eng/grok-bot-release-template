---
name: bot-release
description: Use when a GitHub pr-merged routine wake fires for a bot release repo (bots/<slug>/ layout with bot.yaml), or when the owner says "run the evals", "approve" or "hold" for a pending bot release.
---
# Bot release

One procedure for every bot whose setup lives in a release repo. Each bot runs it from its own routine and its own chat. Everything bot-specific comes from `bots/<slug>/bot.yaml`.

## Inputs

- **repo** and **slug**, given by the bot's routine prompt (for example `syolab-eng/grok-bot-release-lab`, `account-mongodb`).
- **bot.yaml** at `bots/<slug>/bot.yaml`: bot name and id, path, branch, approvers, managed_skills, version_skill, evals.
- All GitHub reads use the cursor-github connector, read-only. Never create branches, commits, tags or PRs from this skill. Never create or modify GitHub PATs.

## Part 1. Routine wake: build the summary (background)

1. From the pr-merged event, take the PR number and the merge commit SHA. Ignore merges into any branch other than bot.yaml `branch`.
2. List the PR's changed files (listPullRequestFiles). **Scope:** keep only paths under `bots/<slug>/`. If none, end quietly. Do not wake the parent, do not message anyone. Another bot's release is not yours.
3. Read at the merge SHA (getFileContents with ref): `bot.yaml`, `VERSION`, `CHANGELOG.md`, every `skills/<id>/SKILL.md` for ids in managed_skills, and the evals file.
4. Read the parent version: same files at the PR's base SHA (or the merge commit's first parent).
5. **End quietly** if nothing under `skills/` or the evals file changed and VERSION did not change (for example a README-only edit inside the folder).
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
     - **bot.yaml changed:** quote the change, since it changes what gets applied.
7. Wake the parent (WakeParent) with: the summary, the exact new SKILL.md text for each changed managed skill, the exact evals file text, and the new VERSION. Then end.

## Part 2. Parent: show the summary and ask for the eval go-ahead

1. Send the summary in exactly this shape, nothing more (about 8 lines). Leave out any line that has nothing to say, except Flags.

   ```
   **<Bot name> v<old> → v<new>** · [PR #<n>](<url>) merged by <name>
   > <CHANGELOG entry for the new version, one line>

   **Changes**
   - `<skill id>`: <what it now does differently, one plain line>
   - Evals: <n> cases (<r> required)<, plus what was added, removed or loosened>

   **Flags:** none  (or a comma list: no version bump, no changelog, downgrade, weakened evals, widened powers, unmanaged skill, bot.yaml changed)
   **Not applied:** <changed files outside bots/<slug>/, comma list>

   Reply **run the evals** to test it.
   ```

   For a first release write `v<new> (first release)` instead of `v<old> → v<new>`. Put widened powers or a downgrade on its own bold line above Changes. No narrative paragraphs, no restating the eval prompts.
2. Eval runs only start from a message the owner types, not from a wake, so do not try to start them here.
3. Do not apply anything yet. While evals run, send no progress messages; send only the results.

## Part 3. Owner typed "run the evals": run and grade

1. For each case in the evals file, replace `{VERSION}` with the new VERSION in every check.
2. Run each case twice, in parallel where possible:
   - **Candidate:** the case prompt with the new SKILL.md as a skillOverlay for each changed managed skill id.
   - **Control:** the same prompt with no overlay (the skill installed now).
3. Grade each reply:
   - `must_include`: every string appears (case-insensitive substring).
   - `must_include_any`: at least one string appears.
   - `must_not_include`: none appears.
   - `grader_note`: judge the reply against the note and the SKILL.md for that side.
   - A case passes only if all its checks pass.
4. The control is expected to miss the new version string (for example it says v0.1.0 while the check wants v0.2.0). Report it, but do not count it as a regression.

## Part 4. Results and decision

1. Send the results in exactly this shape:

   ```
   **Recommend: Approve** (or **Recommend: Hold**) · v<new> passes <n> of <m> checks, installed <n> of <m>

   | Case | Installed | v<new> |
   | --- | --- | --- |
   | <id>* | ❌ 1/3 | ✅ 3/3 |
   | <id> | ✅ 2/2 | ✅ 2/2 |

   \* required. <One line on why installed failures are expected, if they are.>
   <Only if a required case failed on v<new>: "Failed: <id> missed <what>." and the reply quoted in one line.>
   ```

   No other prose. Do not quote passing replies.
2. **HOLD rule:** if any required case fails on the candidate, recommend Hold. Otherwise recommend Approve. Optional failures and flags do not block on their own; widened powers always gets an explicit line.
3. Ask with a widget: "Release <bot name> v<new>?" with options **Approve release v<new>** and **Hold v<new>**.

## Part 5. Apply or hold

1. **Apply only on Approve, in an owner chat turn of this bot.** Bot-scoped skill writes do not work from a routine, a wake or a resume. On a shared bot only the owner or a manager can approve.
2. On Approve: write each changed managed skill to this bot with UpdateSkill, scope bot, using the exact SKILL.md text from the merge commit. Never write skills outside managed_skills. The version skill (bot.yaml version_skill) must end up with the new Current release, date and Latest change lines.
3. Confirm by answering "which version are you running?" from the new version skill.
4. On Hold: change nothing. Say the fix goes in a new PR with a higher patch version (for example vY.1), so main and the installed version do not get confused.

## Rules

- Nothing is applied without the approver's explicit Approve.
- Access, credentials and memory never come from the repo.
- Short, plain messages. No em-dashes.
