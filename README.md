# Grok Bot release template

A GitHub template for putting any Grok Bot under release management. Each bot keeps its version skill and eval cases in `bots/<slug>/`. After a pull request merges, that bot's routine follows the shared `bot-release` skill, posts a short summary, and writes the skill only after the owner approves.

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

## Quick start

1. On GitHub, choose **Use this template** and keep the new repo private.
2. Add that repo to the Cursor GitHub App's repository access.
3. In the bot owner's Grok Bot, paste `docs/bot-release-skill.md` and say: save this as a shared skill named bot-release.
4. Copy `bots/example-bot/` to `bots/<slug>/` and fill in `bot.yaml`, the skill, `VERSION`, `CHANGELOG.md`, and the evals.
5. In that bot's own chat, create its routine from `routines/ROUTINE-TEMPLATE.md`.
6. Ship a change on a branch, merge the pull request, type `run the evals` in the bot's chat, then Approve or Hold.

## Docs

- [User guide](docs/USER-GUIDE.md)
- [Shared skill copy](docs/bot-release-skill.md)
- [Routine template](routines/ROUTINE-TEMPLATE.md)
- [Example bot](bots/example-bot/bot.yaml)
- [Template changelog](CHANGELOG.md)
