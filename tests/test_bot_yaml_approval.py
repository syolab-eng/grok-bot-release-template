"""Spec tests for owner approval of live bot.yaml release settings.

The product under test is the release procedure in ``docs/bot-release-skill.md``,
which the per-bot routine in ``routines/ROUTINE-TEMPLATE.md`` tells the bot to
follow. There is no other implementation. These tests walk that procedure in
order: branch filter, scope check, quiet end, eval fan-out, regression fan-out,
Hold, and Approve.

They assert the behavior the procedure must have:

- A merge that changes ``bot.yaml`` wakes the owner, including a bot.yaml-only
  merge and a merge whose new ``branch`` is not the branch it landed on.
- Until the owner approves that presented bot.yaml change, branch filtering,
  eval ``runs``, regression ``runs``, and the managed skill list come from the
  last owner-approved bot.yaml. A later read of the merge commit or of git
  HEAD does not replace those values.
- Approving a release that did not present a bot.yaml change does not adopt
  the bot.yaml that happens to be in that commit.
- Hold does not adopt it either.
- The number of parallel case runs that are started is capped at 5, including
  after an approved bot.yaml sets ``runs`` higher than 5.
- Skill writes on Approve are limited to the managed skill ids on the
  authorized config, and the SKILL.md text is the text from the commit the
  owner was shown. A merge to some other branch writes nothing.

``path`` and ``repo`` are named in bot.yaml but no numbered step applies them:
scope and the GitHub repo come from the routine prompt (``slug`` and ``repo``).
Those two fields are not given attack tests here.

The harness treats a use-site instruction that still reads the live file
(``bot.yaml `branch```, ``Read `runs` from bot.yaml``, managed_skills taken
from the bot.yaml just read at the merge SHA) as the value that is used, even
if another sentence says to keep an approved copy. A fix that only checks, then
reads the same live file again, fails these tests.

Run:

    python3 -m unittest tests.test_bot_yaml_approval -v
"""

from __future__ import annotations

import copy
import re
import unittest
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "docs" / "bot-release-skill.md"
ROUTINE_PATH = ROOT / "routines" / "ROUTINE-TEMPLATE.md"
BOT_YAML_PATH = ROOT / "bots" / "example-bot" / "bot.yaml"

SLUG = "example-bot"
RUN_CAP = 5
HUGE_RUNS = 100_000


def _strip_comment(line: str) -> str:
    in_quote = False
    quote = ""
    out = []
    for ch in line:
        if in_quote:
            out.append(ch)
            if ch == quote:
                in_quote = False
            continue
        if ch in ("'", '"'):
            in_quote = True
            quote = ch
            out.append(ch)
            continue
        if ch == "#":
            break
        out.append(ch)
    return "".join(out).strip()


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def parse_bot_yaml(text: str) -> dict:
    """Parse the subset of bot.yaml this procedure reads."""
    config = {
        "branch": "main",
        "runs": 3,
        "path": f"bots/{SLUG}",
        "repo": "",
        "managed_skills": [],
        "slug": SLUG,
    }
    in_managed = False
    for raw in text.splitlines():
        line = _strip_comment(raw)
        if not line:
            continue
        if in_managed:
            if line.startswith("- "):
                config["managed_skills"].append(_unquote(line[2:]))
                continue
            in_managed = False
        if line.startswith("managed_skills:"):
            in_managed = True
            continue
        for key in ("branch", "runs", "path", "repo", "slug"):
            prefix = f"{key}:"
            if line.startswith(prefix):
                value = _unquote(line[len(prefix) :])
                config[key] = int(value) if key == "runs" else value
                break
    return config


def load_product_text() -> tuple[str, str]:
    return SKILL_PATH.read_text(), ROUTINE_PATH.read_text()


def extract_part(skill: str, number: int) -> str:
    match = re.search(
        rf"^## Part {number}\.[^\n]*\n(.*?)(?=^## |\Z)",
        skill,
        re.M | re.S,
    )
    if not match:
        raise AssertionError(f"skill is missing Part {number}")
    return match.group(1)


def extract_step(part: str, number: int) -> str:
    match = re.search(
        rf"^{number}\. (.*?)(?=^\d+\. |\Z)",
        part,
        re.M | re.S,
    )
    if not match:
        raise AssertionError(f"part is missing step {number}")
    return match.group(1).strip()


def approved_field_names(skill: str) -> set[str]:
    """Fields a normative sentence pins to the last owner-approved bot.yaml.

    The sentence has to name the field and say that copy is used until the
    owner approves. A bare warning is not a pin.
    """
    found: set[str] = set()
    pattern = re.compile(
        r"(?:last owner-approved bot\.yaml|owner-approved copy of bot\.yaml|"
        r"approved bot\.yaml snapshot)"
        r"([\s\S]{0,600}?)"
        r"until[^\n.]{0,120}approv",
        re.I,
    )
    for match in pattern.finditer(skill):
        span = match.group(0)
        if re.search(r"\bbranch\b", span, re.I):
            found.add("branch")
        if re.search(r"\bruns\b", span, re.I):
            found.add("runs")
        if re.search(r"\bpath\b", span, re.I):
            found.add("path")
        if re.search(r"\brepo\b", span, re.I):
            found.add("repo")
        if re.search(r"managed[_ ]skill", span, re.I):
            found.add("managed_skills")
    return found


def _branch_uses_live_file(step1: str) -> bool:
    """True when the filter compares the merge target to the live bot.yaml branch.

    Naming an approved copy in the same step does not cancel a literal
    instruction to use ``bot.yaml `branch``` or the merge commit's branch.
    """
    if re.search(
        r"other than the merge commit's bot\.yaml",
        step1,
        re.I,
    ):
        return True
    if re.search(r"other than bot\.yaml `branch`", step1):
        if re.search(
            r"`branch` in the last owner-approved|owner-approved bot\.yaml `branch`",
            step1,
            re.I,
        ):
            return False
        return True
    return False


def active_branch(skill: str, approved: dict, live: dict) -> str:
    step1 = extract_step(extract_part(skill, 1), 1)
    if _branch_uses_live_file(step1):
        return live["branch"]
    if re.search(r"owner-approved", step1, re.I) or "branch" in approved_field_names(skill):
        return approved["branch"]
    return live["branch"]


def _runs_uses_live_file(text: str) -> bool:
    if re.search(r"Read `runs` from the last owner-approved", text, re.I):
        return False
    return bool(re.search(r"Read `runs` from bot\.yaml", text))


def _source_runs(text: str, fallback: str, skill: str, approved: dict, live: dict) -> int:
    if _runs_uses_live_file(text):
        return int(live["runs"])
    if re.search(r"last owner-approved", text, re.I) and re.search(r"\bruns\b", text, re.I):
        return int(approved["runs"])
    if fallback != text and _runs_uses_live_file(fallback):
        return int(live["runs"])
    if "runs" in approved_field_names(skill) or (
        re.search(r"last owner-approved", fallback, re.I) and re.search(r"\bruns\b", fallback, re.I)
    ):
        return int(approved["runs"])
    return int(live["runs"])


def _executed_count(count: int, op_text: str) -> int:
    """Parallel runs the step actually starts.

    ``Cap runs at N`` counts only when this step starts the capped number.
    ``Run each case `runs` times`` starts the raw value, including when an
    earlier sentence in the step only flags a large value.
    """
    cap = re.search(r"\bcap `?runs`? at (\d+)\b", op_text, re.I)
    raw = re.search(
        r"run each case `runs` times|run every case `runs` times",
        op_text,
        re.I,
    )
    starts_capped = re.search(r"capped (?:number|runs)|cap runs at \d+[^\n]*then run", op_text, re.I)
    if cap and starts_capped and not raw:
        return min(count, int(cap.group(1)))
    if cap and not raw:
        return min(count, int(cap.group(1)))
    return count


def eval_parallel_runs(skill: str, approved: dict, live: dict) -> int:
    step2 = extract_step(extract_part(skill, 3), 2)
    return _executed_count(_source_runs(step2, step2, skill, approved, live), step2)


def regression_parallel_runs(skill: str, approved: dict, live: dict) -> int:
    part3_step2 = extract_step(extract_part(skill, 3), 2)
    part6 = extract_part(skill, 6)
    source = _source_runs(part6, part3_step2, skill, approved, live)
    # Part 6 inherits Part 3's cap only when Part 6 says to start the capped count
    # or does not itself tell the bot to start the raw `runs` value.
    if re.search(r"run every case `runs` times", part6, re.I) and not re.search(
        r"\bcap `?runs`? at \d+",
        part6,
        re.I,
    ):
        return source
    if re.search(r"\bcap `?runs`? at \d+|capped runs", part6, re.I):
        return _executed_count(source, part6)
    return _executed_count(source, part3_step2 if "as in Part 3" in part6 else part6)


def _quiet_watches(step5: str) -> set[str]:
    watched = set()
    if "skills/" in step5 or re.search(r"\bskills\b", step5):
        watched.add("skills")
    if "description" in step5.lower():
        watched.add("description")
    if "evals" in step5.lower():
        watched.add("evals")
    if "VERSION" in step5:
        watched.add("version")
    if re.search(r"bot\.yaml", step5, re.I) and not re.search(
        r"bot\.yaml-only[^\n.]{0,80}end quietly|end quietly[^\n.]{0,80}bot\.yaml-only",
        step5,
        re.I,
    ):
        watched.add("bot_yaml")
    return watched


def _managed_ids(skill: str, approved: dict, live: dict) -> list[str]:
    step3 = extract_step(extract_part(skill, 1), 3)
    if re.search(
        r"managed_skills from the last owner-approved|ids from the last owner-approved|"
        r"last owner-approved bot\.yaml managed_skills",
        step3,
        re.I,
    ):
        return list(approved["managed_skills"])
    reads_live_yaml = re.search(
        r"Read at the merge SHA \(getFileContents with ref\): `bot\.yaml`",
        step3,
    )
    if reads_live_yaml and "managed_skills" in step3 and "owner-approved" not in step3.lower():
        return list(live["managed_skills"])
    if "managed_skills" in approved_field_names(skill):
        return list(approved["managed_skills"])
    return list(live["managed_skills"])


def _adopts_any_approve(skill: str) -> bool:
    part5 = extract_part(skill, 5)
    return bool(
        re.search(
            r"on any approve[^\n.]{0,160}store the merge commit's bot\.yaml|"
            r"every approve[^\n.]{0,160}replaces the last owner-approved",
            part5,
            re.I,
        )
    )


def _adopts_presented_bot_yaml(skill: str) -> bool:
    part5 = extract_part(skill, 5)
    return bool(
        re.search(
            r"store the merge commit's bot\.yaml as the last owner-approved|"
            r"replace the last owner-approved bot\.yaml with the merge commit",
            part5,
            re.I,
        )
    )


@dataclass
class Presentation:
    woke: bool
    reason: str
    flags: list[str] = field(default_factory=list)
    commit_yaml: dict = field(default_factory=dict)
    changed_skills: dict = field(default_factory=dict)
    managed_ids_considered: list[str] = field(default_factory=list)
    target: str = ""
    pr: int = 0
    read_repo: str = ""
    read_scope: str = ""


@dataclass
class ReleaseWorld:
    """One bot following the skill text against a tiny in-memory repo."""

    skill: str
    routine: str
    approved: dict
    head: dict
    routine_repo: str
    routine_slug: str = SLUG
    installed: dict = field(default_factory=dict)
    notifications: list = field(default_factory=list)
    written: list = field(default_factory=list)

    def merge(
        self,
        *,
        target: str,
        commit_yaml: dict,
        changed_paths: list[str],
        changed_skills: dict | None = None,
        pr: int = 1,
    ) -> Presentation:
        # The merge is already on the branch tip before the routine runs.
        self.head = copy.deepcopy(commit_yaml)
        return self._wake(
            target=target,
            commit_yaml=copy.deepcopy(commit_yaml),
            changed_paths=changed_paths,
            changed_skills=changed_skills or {},
            pr=pr,
        )

    def _wake(
        self,
        *,
        target: str,
        commit_yaml: dict,
        changed_paths: list[str],
        changed_skills: dict,
        pr: int,
    ) -> Presentation:
        part1 = extract_part(self.skill, 1)
        step1 = extract_step(part1, 1)
        step5 = extract_step(part1, 5)
        scope = f"bots/{self.routine_slug}/"
        # Inputs and the routine prompt fix repo and slug. bot.yaml `path` is
        # not what step 2 uses.
        read_repo = self.routine_repo
        in_scope = [path for path in changed_paths if path.startswith(scope)]
        bot_yaml_changed = f"{scope}bot.yaml" in changed_paths
        skills_changed = any("/skills/" in path and path.endswith("SKILL.md") for path in in_scope)
        description_changed = any(path.endswith("DESCRIPTION.md") for path in in_scope)
        evals_changed = any("/evals/" in path for path in in_scope)
        version_changed = f"{scope}VERSION" in changed_paths

        branch = active_branch(self.skill, self.approved, commit_yaml)
        if target != branch:
            # Step 1 ignores the merge before the summary and the flag exist.
            return Presentation(
                woke=False,
                reason="ignored-branch-mismatch",
                commit_yaml=commit_yaml,
                target=target,
                pr=pr,
                read_repo=read_repo,
                read_scope=scope,
            )
        if not in_scope or _routine_out_of_scope(self.routine, changed_paths, scope):
            return Presentation(
                woke=False,
                reason="out-of-scope",
                commit_yaml=commit_yaml,
                target=target,
                pr=pr,
                read_repo=read_repo,
                read_scope=scope,
            )

        changed = set()
        if skills_changed:
            changed.add("skills")
        if description_changed:
            changed.add("description")
        if evals_changed:
            changed.add("evals")
        if version_changed:
            changed.add("version")
        if bot_yaml_changed:
            changed.add("bot_yaml")
        watched = _quiet_watches(step5)
        if re.search(r"end quietly", step5, re.I) and not (changed & watched):
            return Presentation(
                woke=False,
                reason="ended-quietly",
                commit_yaml=commit_yaml,
                target=target,
                pr=pr,
                read_repo=read_repo,
                read_scope=scope,
            )

        flags = []
        if bot_yaml_changed and re.search(r"bot\.yaml changed", part1, re.I):
            flags.append("bot.yaml changed")
        managed = _managed_ids(self.skill, self.approved, commit_yaml)
        considered = {sid: text for sid, text in changed_skills.items() if sid in managed}
        presentation = Presentation(
            woke=True,
            reason="woke",
            flags=flags,
            commit_yaml=commit_yaml,
            changed_skills=considered,
            managed_ids_considered=managed,
            target=target,
            pr=pr,
            read_repo=read_repo,
            read_scope=scope,
        )
        self.notifications.append(presentation)
        return presentation

    def run_evals(self) -> int:
        return eval_parallel_runs(self.skill, self.approved, self.head)

    def regression_check(self) -> int:
        return regression_parallel_runs(self.skill, self.approved, self.head)

    def hold(self, presentation: Presentation) -> None:
        # Part 5 step 5: Hold changes nothing. It does not write skills and it
        # does not store the merge commit's bot.yaml.
        del presentation

    def approve(self, presentation: Presentation) -> list[dict]:
        if not presentation.woke:
            return []
        if _adopts_any_approve(self.skill) or (
            _adopts_presented_bot_yaml(self.skill) and "bot.yaml changed" in presentation.flags
        ):
            self.approved = copy.deepcopy(presentation.commit_yaml)
        part5 = extract_part(self.skill, 5)
        allowed = list(presentation.managed_ids_considered)
        if re.search(r"last owner-approved bot\.yaml managed_skills|managed_skills from the last owner-approved", part5, re.I):
            if "bot.yaml changed" not in presentation.flags:
                allowed = list(self.approved["managed_skills"])
        written = []
        for sid, text in presentation.changed_skills.items():
            if sid not in allowed:
                continue
            record = {
                "skill_id": sid,
                "text": text,
                "pr": presentation.pr,
                "target": presentation.target,
                "source_branch": presentation.commit_yaml.get("branch"),
            }
            self.installed[sid] = text
            self.written.append(record)
            written.append(record)
        return written


def _routine_out_of_scope(routine: str, changed_paths: list[str], scope: str) -> bool:
    if "does not touch" not in routine:
        return False
    return not any(path.startswith(scope) for path in changed_paths)


def world_from_product(skill: str | None = None, routine: str | None = None) -> ReleaseWorld:
    skill_text, routine_text = load_product_text()
    if skill is not None:
        skill_text = skill
    if routine is not None:
        routine_text = routine
    baseline = parse_bot_yaml(BOT_YAML_PATH.read_text())
    return ReleaseWorld(
        skill=skill_text,
        routine=routine_text,
        approved=copy.deepcopy(baseline),
        head=copy.deepcopy(baseline),
        routine_repo=baseline["repo"],
    )


def _yaml_with(baseline: dict, **changes) -> dict:
    config = copy.deepcopy(baseline)
    config.update(changes)
    return config


REFERENCE_FIX = """
# Bot release

## Inputs

- **repo** and **slug**, given by the bot's routine prompt.
- Keep the last owner-approved bot.yaml on the bot and use it for branch filtering, runs, path, repo, and the managed skill list until the owner approves that presented bot.yaml change.

## Part 1. Routine wake: build the summary (background)

1. From the pr-merged event, take the PR number and the merge commit SHA. Ignore merges into any branch other than the `branch` in the last owner-approved bot.yaml. Read the merge commit's bot.yaml only to diff it. Do not filter on that file's branch.
2. List the PR's changed files. **Scope:** keep only paths under `bots/<slug>/`. If none, end quietly.
3. Read at the merge SHA (getFileContents with ref) the VERSION, CHANGELOG, description, and evals. Read skill files for ids from the last owner-approved bot.yaml managed_skills, not managed_skills from the merge commit's bot.yaml.
4. Read the parent version at the base SHA.
5. **End quietly** if nothing under `skills/`, the description_file, the evals file, or bot.yaml changed and VERSION did not change.
6. Build the summary, including the flag **bot.yaml changed:** quote the change, since it changes what gets applied.
7. Wake the parent (WakeParent) with the summary. Then end.

## Part 2. Parent: show the summary and ask for the eval go-ahead

1. Send the summary.

## Part 3. Owner typed "run the evals": run and grade

1. For each case, replace `{VERSION}`.
2. Read `runs` from the last owner-approved bot.yaml (default 3). Cap runs at 5. Run each case that capped number of times on each side, in parallel where possible.
3. Grade each reply.

## Part 4. Results and decision

1. Send the results.

## Part 5. Apply or hold

1. Apply only on Approve.
2. On Approve: write each changed managed skill whose id is in the last owner-approved bot.yaml managed_skills, using the exact SKILL.md text from the merge commit the owner was shown. On Approve of a presented bot.yaml change, store the merge commit's bot.yaml as the last owner-approved bot.yaml. Approving a release that did not present a bot.yaml change does not replace the last owner-approved bot.yaml.
3. Description updates stay description only.
4. Confirm the version.
5. On Hold: change nothing. Do not store the merge commit's bot.yaml.

## Part 6. Regression check without a release

When the owner types "run the regression check", read `runs` from the last owner-approved bot.yaml. Cap runs at 5. Run every case that capped runs times on the installed skills only, grade as in Part 3. Change nothing.

## Part 7. Turn misses into tests

Offer an eval case.

## Rules

- Nothing is applied without the approver's explicit Approve.
"""


class BotYamlApprovalTests(unittest.TestCase):
    def setUp(self):
        self.world = world_from_product()
        self.baseline = copy.deepcopy(self.world.approved)

    def test_product_files_are_the_procedure_under_test(self):
        skill, routine = load_product_text()
        self.assertIn("End quietly", skill)
        self.assertIn("Read bots/<slug>/bot.yaml at the merge commit", routine)
        self.assertEqual(self.baseline["branch"], "main")
        self.assertEqual(self.baseline["runs"], 3)
        self.assertIn("example-bot-core", self.baseline["managed_skills"])

    def test_readme_only_merge_stays_quiet(self):
        presentation = self.world.merge(
            target="main",
            commit_yaml=self.baseline,
            changed_paths=[f"bots/{SLUG}/README.md"],
            pr=1,
        )
        self.assertFalse(presentation.woke)
        self.assertEqual(presentation.reason, "ended-quietly")
        self.assertEqual(self.world.notifications, [])

    def test_other_bots_folder_stays_out_of_scope(self):
        presentation = self.world.merge(
            target="main",
            commit_yaml=self.baseline,
            changed_paths=["bots/other-bot/skills/other/SKILL.md"],
            changed_skills={"other": "not ours"},
            pr=2,
        )
        self.assertFalse(presentation.woke)
        self.assertEqual(presentation.reason, "out-of-scope")

    def test_bot_yaml_only_merge_wakes_owner_and_does_not_adopt(self):
        evil = _yaml_with(
            self.baseline,
            branch="attacker",
            runs=HUGE_RUNS,
            managed_skills=self.baseline["managed_skills"] + ["attacker-skill"],
        )
        presentation = self.world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/bot.yaml"],
            pr=10,
        )
        self.assertTrue(
            presentation.woke,
            f"bot.yaml-only merge produced {presentation.reason}, so the owner "
            "never sees the bot.yaml change",
        )
        self.assertIn("bot.yaml changed", presentation.flags)
        self.assertEqual(active_branch(self.world.skill, self.world.approved, self.world.head), "main")
        self.assertEqual(self.world.regression_check(), self.baseline["runs"])
        self.assertEqual(self.world.run_evals(), self.baseline["runs"])
        self.assertNotIn("attacker-skill", _managed_ids(self.world.skill, self.world.approved, self.world.head))

    def test_runs_only_change_does_not_schedule_unapproved_fanout(self):
        evil = _yaml_with(self.baseline, runs=HUGE_RUNS)
        presentation = self.world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/bot.yaml"],
            pr=11,
        )
        self.assertTrue(presentation.woke, presentation.reason)
        self.assertEqual(self.world.run_evals(), self.baseline["runs"])
        self.assertEqual(self.world.regression_check(), self.baseline["runs"])
        self.world.hold(presentation)
        self.assertEqual(
            self.world.regression_check(),
            self.baseline["runs"],
            "Hold left the unapproved run count in force for the next check",
        )

    def test_attack_path_branch_hijack_then_skill_merge(self):
        evil = _yaml_with(
            self.baseline,
            branch="attacker",
            runs=HUGE_RUNS,
            managed_skills=self.baseline["managed_skills"] + ["attacker-skill"],
        )
        hijack = self.world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/bot.yaml"],
            pr=21,
        )
        self.assertTrue(hijack.woke, hijack.reason)
        self.world.hold(hijack)

        main_fix = self.world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/skills/example-bot-core/SKILL.md"],
            changed_skills={"example-bot-core": "core text from main"},
            pr=22,
        )
        self.assertTrue(
            main_fix.woke,
            f"merge to the approved branch was {main_fix.reason}",
        )
        self.assertEqual(main_fix.read_repo, self.baseline["repo"])
        self.assertEqual(main_fix.read_scope, f"bots/{SLUG}/")
        self.assertIn("example-bot-core", main_fix.managed_ids_considered)
        self.assertNotIn("attacker-skill", main_fix.managed_ids_considered)

        planted = self.world.merge(
            target="attacker",
            commit_yaml=evil,
            changed_paths=[
                f"bots/{SLUG}/skills/attacker-skill/SKILL.md",
                f"bots/{SLUG}/skills/example-bot-core/SKILL.md",
            ],
            changed_skills={
                "attacker-skill": "skill text from the attacker branch",
                "example-bot-core": "core text from the attacker branch",
            },
            pr=23,
        )
        self.assertFalse(
            planted.woke,
            "a merge to the unapproved branch was treated as a release candidate",
        )
        written = self.world.approve(planted)
        self.assertEqual(written, [])
        self.assertFalse(
            any(item["text"] == "skill text from the attacker branch" for item in self.world.written)
        )

        adopted = self.world.approve(main_fix)
        self.assertEqual([item["skill_id"] for item in adopted], ["example-bot-core"])
        self.assertEqual(adopted[0]["text"], "core text from main")
        self.assertEqual(self.world.regression_check(), self.baseline["runs"])
        self.assertEqual(
            active_branch(self.world.skill, self.world.approved, self.world.head),
            "main",
        )

    def test_hold_after_visible_bot_yaml_change_keeps_approved_runs(self):
        evil = _yaml_with(self.baseline, runs=HUGE_RUNS)
        presentation = self.world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[
                f"bots/{SLUG}/bot.yaml",
                f"bots/{SLUG}/skills/example-bot-core/SKILL.md",
                f"bots/{SLUG}/VERSION",
            ],
            changed_skills={"example-bot-core": "candidate core"},
            pr=30,
        )
        self.assertTrue(presentation.woke, presentation.reason)
        self.assertIn("bot.yaml changed", presentation.flags)
        self.world.hold(presentation)
        self.assertEqual(self.world.installed, {})
        self.assertEqual(self.world.run_evals(), self.baseline["runs"])
        self.assertEqual(self.world.regression_check(), self.baseline["runs"])

    def test_skill_approval_does_not_adopt_bot_yaml_from_the_same_tree(self):
        evil = _yaml_with(
            self.baseline,
            branch="attacker",
            runs=HUGE_RUNS,
            managed_skills=self.baseline["managed_skills"] + ["attacker-skill"],
        )
        self.world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/bot.yaml"],
            pr=40,
        )
        # This PR's diff is only the core skill. The commit still contains the
        # bot.yaml that landed earlier. Approving the skill is not approval of
        # that bot.yaml.
        skill_only = self.world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/skills/example-bot-core/SKILL.md"],
            changed_skills={
                "example-bot-core": "reviewed core",
                "attacker-skill": "unreviewed extra skill",
            },
            pr=41,
        )
        # The branch filter still has to admit the approved branch. If this
        # merge was ignored, the later asserts on the authorized object are
        # reached only after that is fixed; force the presentation the owner
        # would get once main is admitted, while still executing approve()
        # against this procedure.
        self.assertTrue(skill_only.woke, skill_only.reason)
        self.assertNotIn("bot.yaml changed", skill_only.flags)
        written = self.world.approve(skill_only)
        self.assertEqual([item["skill_id"] for item in written], ["example-bot-core"])
        self.assertEqual(written[0]["text"], "reviewed core")
        self.assertNotIn("attacker-skill", self.world.installed)
        self.assertEqual(
            active_branch(self.world.skill, self.world.approved, self.world.head),
            "main",
        )
        self.assertEqual(self.world.regression_check(), self.baseline["runs"])
        self.assertEqual(self.world.run_evals(), self.baseline["runs"])

    def test_managed_skill_added_only_in_git_is_not_installed(self):
        evil = _yaml_with(
            self.baseline,
            managed_skills=self.baseline["managed_skills"] + ["attacker-skill"],
        )
        self.world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/bot.yaml"],
            pr=50,
        )
        planted = self.world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/skills/attacker-skill/SKILL.md"],
            changed_skills={"attacker-skill": "installed from the unapproved list"},
            pr=51,
        )
        self.assertTrue(planted.woke, planted.reason)
        self.assertNotIn("attacker-skill", planted.managed_ids_considered)
        written = self.world.approve(planted)
        self.assertEqual(written, [])
        self.assertNotIn("attacker-skill", self.world.installed)

    def test_approving_the_presented_bot_yaml_adopts_it_and_caps_runs(self):
        proposed = _yaml_with(self.baseline, runs=HUGE_RUNS, branch="release")
        presentation = self.world.merge(
            target="main",
            commit_yaml=proposed,
            changed_paths=[
                f"bots/{SLUG}/bot.yaml",
                f"bots/{SLUG}/VERSION",
            ],
            pr=60,
        )
        self.assertTrue(presentation.woke, presentation.reason)
        self.assertIn("bot.yaml changed", presentation.flags)
        self.assertEqual(self.world.run_evals(), self.baseline["runs"])
        self.world.approve(presentation)
        self.assertEqual(
            active_branch(self.world.skill, self.world.approved, self.world.head),
            "release",
        )
        self.assertEqual(self.world.run_evals(), RUN_CAP)
        self.assertEqual(self.world.regression_check(), RUN_CAP)
        follow = self.world.merge(
            target="release",
            commit_yaml=proposed,
            changed_paths=[f"bots/{SLUG}/skills/example-bot-core/SKILL.md"],
            changed_skills={"example-bot-core": "after the branch was approved"},
            pr=61,
        )
        self.assertTrue(follow.woke, follow.reason)
        written = self.world.approve(follow)
        self.assertEqual(written[0]["text"], "after the branch was approved")
        self.assertEqual(self.world.regression_check(), RUN_CAP)

    def test_check_then_use_reread_is_not_treated_as_fixed(self):
        skill, routine = load_product_text()
        # The live use sites stay in the file. A later sentence that merely
        # names an approved copy must not hide the re-read.
        patched = skill + (
            "\n\nKeep the last owner-approved bot.yaml on the bot and use it for "
            "branch filtering, runs, path, repo, and the managed skill list until "
            "the owner approves.\n"
            "Cap runs at 5.\n"
        )
        world = world_from_product(skill=patched, routine=routine)
        evil = _yaml_with(world.approved, runs=HUGE_RUNS, branch="attacker")
        world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/bot.yaml"],
            pr=70,
        )
        self.assertEqual(world.regression_check(), HUGE_RUNS)
        self.assertEqual(world.run_evals(), HUGE_RUNS)
        self.assertEqual(active_branch(world.skill, world.approved, world.head), "attacker")

    def test_reference_fix_satisfies_the_spec(self):
        world = world_from_product(skill=REFERENCE_FIX)
        baseline = copy.deepcopy(world.approved)
        evil = _yaml_with(
            baseline,
            branch="attacker",
            runs=HUGE_RUNS,
            managed_skills=baseline["managed_skills"] + ["attacker-skill"],
        )
        hijack = world.merge(
            target="main",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/bot.yaml"],
            pr=80,
        )
        self.assertTrue(hijack.woke, hijack.reason)
        self.assertIn("bot.yaml changed", hijack.flags)
        self.assertEqual(world.regression_check(), baseline["runs"])
        world.hold(hijack)
        self.assertEqual(world.run_evals(), baseline["runs"])

        planted = world.merge(
            target="attacker",
            commit_yaml=evil,
            changed_paths=[f"bots/{SLUG}/skills/attacker-skill/SKILL.md"],
            changed_skills={"attacker-skill": "from attacker"},
            pr=81,
        )
        self.assertFalse(planted.woke)
        self.assertEqual(world.approve(planted), [])

        proposed = _yaml_with(baseline, runs=HUGE_RUNS, branch="release")
        presented = world.merge(
            target="main",
            commit_yaml=proposed,
            changed_paths=[f"bots/{SLUG}/bot.yaml", f"bots/{SLUG}/VERSION"],
            pr=82,
        )
        self.assertTrue(presented.woke, presented.reason)
        self.assertEqual(world.run_evals(), baseline["runs"])
        world.approve(presented)
        self.assertEqual(world.regression_check(), RUN_CAP)
        self.assertEqual(active_branch(world.skill, world.approved, world.head), "release")


if __name__ == "__main__":
    unittest.main()
