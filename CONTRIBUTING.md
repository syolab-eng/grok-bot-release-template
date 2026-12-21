# Contributing

This is for people who improve this template, or a copy of it.

## Propose a change

Open an issue first for a big change. A small fix can go straight to a pull request.

Use the issue forms: bug report or feature request.

## Check a skill change

A change to `docs/bot-release-skill.md`, or to a bot's skills, should still match the user guide: the routine posts a summary and flags, then the approver picks Approve or Hold.

## Try a copy

1. Copy this template into a private repo.
2. Point a scratch bot's routine at that repo.
3. Merge a small change and confirm the summary, the flags, and the Approve or Hold question.

## What not to commit

No customer or company names. No real people. No secrets, ids, or memory.

## Versions

Bump `CHANGELOG.md` on the change, and tag the release with semantic versioning.

- Patch: wording.
- Minor: a new feature.
- Major: a breaking change to `bot.yaml` or the folder layout.

## Pull fixes into a copy

A copy of this template does not update on its own. Compare tags, then cherry-pick `docs/bot-release-skill.md` into your copy. Save that file again as the shared skill named `bot-release`.

## Review

A change to the shared skill needs a CODEOWNERS review. The lines in `.github/CODEOWNERS` stay commented until you replace the placeholder handles.
