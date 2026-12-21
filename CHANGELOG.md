# Changelog

All notable changes to this template will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.2.0] - 2026-12-21
### Added
- A Git-only source control rule in the example core skill, and in every `<slug>-core` that init writes. Instruction, format, and behavior changes open a pull request instead of being edited in chat.

## [2.1.0] - 2026-12-21
### Added
- One-message init. In a bot's chat, `initialize bot-release for <owner>/<repo>` opens the scaffold pull request and creates the pr-merged routine.
- A new `bots/<slug>/` folder is a first release and posts `v0.1.0 (first release)`.

## [2.0.0] - 2026-12-21
### Removed
- Eval cases, the `evals/` folder, and the `evals` and `runs` fields in `bot.yaml`.
- Release grading, regression checks, and the step that turned a miss into a case.
- The release flow is now the summary and flags, then Approve or Hold.

## [1.2.0] - 2026-12-10
### Added
- Knowledge skills for facts, and a bot description file applied on Approve.

## [1.1.0] - 2026-12-10
### Added
- Contributor setup: contributing guide, issue forms, and a commented CODEOWNERS file.
- README section that lists the repo layout.

## [1.0.0] - 2026-12-10
### Added
- Initial template: user guide, shared bot-release skill copy, example bot, routine template, and pull request checklist.
- A core skill for the bot's working instructions, so prompt changes go through a pull request before they are applied.
