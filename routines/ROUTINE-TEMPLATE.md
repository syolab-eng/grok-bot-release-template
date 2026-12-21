# Routine template

The fast path creates this routine for you. In the bot's own chat, send:

```text
initialize bot-release for <owner>/<repo>
```

Init uses the trigger and prompt below, then confirms the routine is active. Merging the scaffold pull request runs the first release check. Paste the line at the bottom only when you are setting the bot up by hand.

Each bot needs its own routine. It delivers to that bot's own chat and runs perpetually. Every routine in the repo fires on every merge. The last sentence of the prompt keeps each bot to its own folder.

Replace `<owner>/<repo>` and `<slug>` before you create the routine by hand.

## Trigger

```json
{"type":"github","repo":"<owner>/<repo>","events":["pr-merged"]}
```

## Prompt

```text
A PR was merged in <owner>/<repo>. Follow the bot-release skill for repo <owner>/<repo>, slug <slug>. Read bots/<slug>/bot.yaml at the merge commit. If the merge does not touch bots/<slug>/, end quietly without waking anyone.
```

## Message to paste

Paste this one line to the bot, in its own chat:

```text
Create a perpetual routine that delivers to this chat. Trigger: {"type":"github","repo":"<owner>/<repo>","events":["pr-merged"]}. Prompt: A PR was merged in <owner>/<repo>. Follow the bot-release skill for repo <owner>/<repo>, slug <slug>. Read bots/<slug>/bot.yaml at the merge commit. If the merge does not touch bots/<slug>/, end quietly without waking anyone.
```
