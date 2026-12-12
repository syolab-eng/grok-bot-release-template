---
name: bot-release
description: Use when a GitHub pr-merged routine wake fires for a bot release repo (bots/<slug>/ layout with bot.yaml), or when the owner says "run the evals", "run the regression check", "approve" or "hold" for a bot release.
---
# Bot release

One procedure for every bot whose setup lives in a release repo. Each bot runs it from its own routine and its own chat. Everything bot-specific comes from the owner-approved copy of `bots/<slug>/bot.yaml`.

## Inputs

- **repo** and **slug**, given by the bot's routine prompt (for example `<owner>/<repo>`, `example-bot`). All reads use this repo and `bots/<slug>/`, never the `repo` or `path` written in a bot.yaml.
- **bot.yaml** at `bots/<slug>/bot.yaml`: bot name and id, path, branch, approvers, managed_skills (usually the version skill, a `<slug>-core` skill with the bot's working instructions, and optional knowledge skills like `<slug>-reference` that hold facts the bot needs), version_skill, description_file (optional, usually `DESCRIPTION.md`), evals, runs (default 3).
- **Approved bot.yaml:** keep the last owner-approved bot.yaml on the bot (in its memory, never read back from git): its exact text and the merge SHA it came from. Use that copy for branch filtering, runs, path, repo, the managed skill list, version_skill, description_file and evals until the owner approves a presented bot.yaml change. A bot.yaml read from git, at a merge commit or at a branch tip, is only a proposal to compare against it. Merging a PR is not approval. If the bot has no approved copy yet (first release), use branch `main` and runs 3 with no managed skills, and present the merge commit's whole bot.yaml as a bot.yaml change.
- **Run cap:** never start more than 5 runs of a case per side, whatever `runs` says.
- All GitHub reads use the cursor-github connector, read-only. Never create branches, commits, tags or PRs from this skill. Never create or modify GitHub PATs.

## Part 1. Routine wake: build the summary (background)

1. From the pr-merged event, take the PR number and the merge commit SHA. Ignore merges into any branch other than `branch` in the last owner-approved bot.yaml. A `branch` value in a merged bot.yaml never decides which merges are read.
2. List the PR's changed files (listPullRequestFiles). **Scope:** keep only paths under `bots/<slug>/`. If none, end quietly. Do not wake the parent, do not message anyone. Another bot's release is not yours.
3. Read at the merge SHA (getFileContents with ref): `bot.yaml` (only to compare it with the last owner-approved bot.yaml), `VERSION`, `CHANGELOG.md`, the description_file if set, the evals file, and every `skills/<id>/SKILL.md` for ids from the last owner-approved bot.yaml managed_skills. If the merge commit's bot.yaml differs from the approved copy and adds managed skill ids, also read those skills, and label them as pending that bot.yaml change.
4. Read the parent version: same files at the PR's base SHA (or the merge commit's first parent).
5. **End quietly** only if nothing under `skills/`, the description_file or the evals file changed, VERSION did not change, and the merge commit's bot.yaml is identical to the last owner-approved bot.yaml (for example a README-only edit inside the folder). A merge that changes only bot.yaml still wakes the parent.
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
     - **Unmanaged skill:** a `skills/<id>/` folder whose id is not in the last owner-approved managed_skills and not added by a presented bot.yaml change (it will not be applied).
     - **bot.yaml changed:** the merge commit's bot.yaml differs from the last owner-approved bot.yaml, from this PR or an earlier one. Quote every changed line, old and new, since it changes what gets applied. It takes effect only if the owner approves this release.
     - **Description changed:** the description_file differs from the bot's current description. Summarize the difference in one line.
7. Wake the parent (WakeParent) with: the merge SHA, the summary, the exact new SKILL.md text for each changed managed skill, the exact evals file text, the exact description_file text if it changed, the exact merge commit bot.yaml text if bot.yaml changed, and the new VERSION. Then end.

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

## Part 3. Owner typed "run the evals": run and grade

1. For each case in the evals file, replace `{VERSION}` with the new VERSION in every check.
2. Read `runs` from the last owner-approved bot.yaml (default 3), never from the merge commit. Cap runs at 5: use the smaller of the two. Run each case that capped number of times on each side, in parallel where possible:
   - **Candidate:** the case prompt with the new SKILL.md as a skillOverlay for each changed managed skill id (including the core skill, if changed).
   - **Control:** the same prompt with no overlay (the skills installed now).
   - A description change cannot be overlaid in an eval run. Say so in one line under the table when only the description changed.
3. Grade each reply:
   - `must_include`: every string appears (case-insensitive substring).
   - `must_include_any`: at least one string appears.
   - `must_not_include`: none appears.
   - `grader_note`: judge the reply against the note and the SKILL.md for that side.
   - A run passes only if all its checks pass.
4. **Majority vote:** a case passes on a side if more than half of its runs pass (2 of 3). Report it as runs passed, for example 2/3.
5. **Regression:** a case that passes on control and fails on candidate. Call each regression out by name. The control missing the new version string is expected, not a regression.
6. Run every case in the file, not only cases tied to the changed skill. Core-behavior cases are the regression net.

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

1. **Apply only on Approve, in an owner chat turn of this bot.** Bot-scoped skill writes do not work from a routine, a wake or a resume. On a shared bot only the owner or a manager can approve.
2. Approve applies to the summary the owner was shown, by its merge SHA. If a later wake for this bot arrived after that summary, apply nothing and ask the owner to review the latest one. Use only the texts carried in that wake; never read them from git again.
3. On Approve: write each changed managed skill whose id is in the last owner-approved bot.yaml managed_skills to this bot with UpdateSkill, scope bot, using the exact SKILL.md text from the merge commit the owner was shown. If the summary presented a bot.yaml change, also write the pending skills that change adds, then store the merge commit's bot.yaml as the last owner-approved bot.yaml, using the exact text and merge SHA carried in the wake. Approving a release that did not present a bot.yaml change keeps the last owner-approved bot.yaml as it is. Never write any other skill. The version skill (version_skill in the approved bot.yaml) must end up with the new Current release, date and Latest change lines.
4. If the description_file changed, set this bot's description with UpdateProfile to its exact text (description only; never change name, title, avatar or settings).
5. Confirm by answering "which version are you running?" from the new version skill.
6. On Hold: change nothing. Do not store the merge commit's bot.yaml; the last owner-approved bot.yaml stays in force for later wakes and checks. Say the fix goes in a new PR with a higher patch version (for example vY.1), so main and the installed version do not get confused.

## Part 6. Regression check without a release

When the owner types **"run the regression check"** (for example after a platform, model, connector or memory change), read `runs` from the last owner-approved bot.yaml (default 3), never from git. Cap runs at 5 and run every case that capped number of times on the installed skills only, grade as in Part 3, and send the same table with one column (Installed). List every failing case. Change nothing. Suggest a new eval case or a skill fix for each failure.

## Part 7. Turn misses into tests

When the owner says the bot got something wrong, offer an eval case for it (id, prompt, required, checks) to add to `bots/<slug>/evals/cases.yaml` in the next PR, so it cannot come back.

## Rules

- Nothing is applied without the approver's explicit Approve. That includes bot.yaml settings: a merged bot.yaml changes nothing until the owner approves it.
- Access, credentials and memory never come from the repo.
- Short, plain messages. No em-dashes.
