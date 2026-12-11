# Grok Bot release template

A GitHub template for putting any Grok Bot under release management. Each bot keeps its version skill, its core instructions, and its eval cases in `bots/<slug>/`. After a pull request merges, that bot's routine follows the shared `bot-release` skill, posts a short summary, and writes the skills only after the owner approves. Every release checks for regressions, and the owner can type `run the regression check` when the platform, model, or memory changes.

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
  check[Owner types run the regression check]
  installed[Grade the installed skills only]

  merge --> wake --> summary --> evals --> runs --> table --> choice
  choice -->|Approve| apply
  choice -->|Hold| hold --> patch
  check --> installed --> table
```

## Quick start

1. On GitHub, choose **Use this template** and keep the new repo private.
2. Add that repo to the Cursor GitHub App's repository access.
3. In the bot owner's Grok Bot, paste `docs/bot-release-skill.md` and say: save this as a shared skill named bot-release.
4. Copy `bots/example-bot/` to `bots/<slug>/`. Fill in [`bot.yaml`](docs/USER-GUIDE.md#finding-your-bots-name-id-and-slug), move the profile instructions into the core skill, and set the version skill, `VERSION`, `CHANGELOG.md`, and the evals.
5. In that bot's own chat, create its routine from `routines/ROUTINE-TEMPLATE.md`.
6. Ship a change on a branch, merge the pull request, type `run the evals` in the bot's chat, then Approve or Hold. After a platform or model change, type `run the regression check`.

## Docs

- [User guide](docs/USER-GUIDE.md)
- [Shared skill copy](docs/bot-release-skill.md)
- [Routine template](routines/ROUTINE-TEMPLATE.md)
- [Example bot](bots/example-bot/bot.yaml)
- [Template changelog](CHANGELOG.md)
