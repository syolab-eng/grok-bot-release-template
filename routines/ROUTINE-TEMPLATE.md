# Routine template

Each bot needs its own routine. It delivers to that bot's own chat and runs perpetually. Every routine in the repo fires on every merge. The last sentence of the prompt keeps each bot to its own folder.

Replace `<owner>/<repo>` and `<slug>` before you create the routine.

## Trigger

```json
{"type":"github","repo":"<owner>/<repo>","events":["pr-merged"]}
```

## Prompt

```text
A PR was merged in <owner>/<repo>. Follow the bot-release skill for repo <owner>/<repo>, slug <slug>. Read bots/<slug>/bot.yaml at the merge commit only to compare it with the last owner-approved bot.yaml; until the owner approves a change, use the approved copy. If the merge does not touch bots/<slug>/, end quietly without waking anyone.
```

## Message to paste

Paste this one line to the bot, in its own chat:

```text
Create a perpetual routine that delivers to this chat. Trigger: {"type":"github","repo":"<owner>/<repo>","events":["pr-merged"]}. Prompt: A PR was merged in <owner>/<repo>. Follow the bot-release skill for repo <owner>/<repo>, slug <slug>. Read bots/<slug>/bot.yaml at the merge commit only to compare it with the last owner-approved bot.yaml; until the owner approves a change, use the approved copy. If the merge does not touch bots/<slug>/, end quietly without waking anyone.
```
