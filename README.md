# Grok Bot release template

A GitHub template for putting any Grok Bot under release management. Each bot keeps its version skill, its core instructions, its knowledge skills, its description, and its eval cases in `bots/<slug>/`. After a pull request merges, that bot's routine follows the shared `bot-release` skill, posts a short summary, and writes the managed skills and the description only after the owner approves. Every release checks for regressions, and the owner can type `run the regression check` when the platform, model, or memory changes.

```mermaid
flowchart TD
  merge[PR merges]
  wake[Routine wakes the bot]
  summary[Summary in the bot chat]
  evals[Owner types run the evals]
  runs[Candidate vs installed runs]
  table[Table and recommendation]
  choice{Approve or Hold}
  apply[Approve writes skills and the description]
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

## What's in the template

```
.
├── .github/  # pull request checklist, owners, and issue forms
│   ├── CODEOWNERS  # who reviews the shared skill, commented until you set handles
│   ├── ISSUE_TEMPLATE/  # forms for bugs, features, and misses
│   │   ├── bot_got_it_wrong.yml  # turn a miss into an eval case
│   │   ├── bug_report.yml  # what happened and what you expected
│   │   ├── config.yml  # blank issues are off
│   │   └── feature_request.yml  # problem, proposal, and whether the layout changes
│   └── PULL_REQUEST_TEMPLATE.md  # checklist for a bot release
├── .gitignore  # local junk and secret files
├── CHANGELOG.md  # template changelog
├── CONTRIBUTING.md  # how to propose a change
├── README.md  # what this template is and how to start
├── bots/  # one folder per bot
│   └── example-bot/  # placeholder bot you copy
│       ├── CHANGELOG.md  # what changed in this bot
│       ├── DESCRIPTION.md  # bot description, applied on Approve
│       ├── VERSION  # current semver
│       ├── bot.yaml  # name, id, slug, skills, description, and evals
│       ├── evals/  # cases for every release
│       │   └── cases.yaml  # version cases, core cases, knowledge cases, and a regression example
│       └── skills/  # skills applied on Approve
│           ├── example-bot-core/  # core skill folder
│           │   └── SKILL.md  # working instructions, moved out of the profile
│           ├── example-bot-reference/  # knowledge skill folder
│           │   └── SKILL.md  # facts the bot should know, not steps
│           └── example-bot-release/  # version skill folder
│               └── SKILL.md  # answers which version is running
├── docs/  # owner guide and the shared skill
│   ├── USER-GUIDE.md  # how to set up a bot and ship a release
│   └── bot-release-skill.md  # shared release skill
└── routines/  # how to create the per-bot routine
    └── ROUTINE-TEMPLATE.md  # pr-merged routine and a paste line
```

## What's managed here and what isn't

| Where | What |
| --- | --- |
| Managed in the repo | Core skill, knowledge skills, version skill, bot description, and eval cases. Versioned, tested, and applied on Approve. |
| Text files | Playbooks, FAQs, and product notes go in a knowledge skill so they are versioned and tested. |
| Not in the repo | Connectors and secrets need a human sign-in and never go in git. Memory is what the bot learns over time. |
| Not yet | PDFs, spreadsheets, and images are uploaded in the app. The bot cannot write them. Routines are planned for a later version. |

The longer note is in [What about routines, files, connectors, memory?](docs/USER-GUIDE.md#what-about-routines-files-connectors-memory).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to propose a change, test it on a scratch bot, and tag a release.

## Docs

- [User guide](docs/USER-GUIDE.md)
- [Shared skill copy](docs/bot-release-skill.md)
- [Routine template](routines/ROUTINE-TEMPLATE.md)
- [Example bot](bots/example-bot/bot.yaml)
- [Template changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md)
