# Profilarr hooks

`.agents/hooks.json` retains the Antigravity registration for `SessionStart`, `PreToolUse` (`run_command`), and `PreInvocation`. Other hosts need their own event wiring. Copying these files alone does not register hooks across providers.

Run the following commands from the Profilarr root. The shared approval rules in `AGENTS.md` apply even without hooks.

## Session start and recovery

When a fresh brief is missing at session start or after compaction, run `python3 .agents/scripts/session_brief.py`. Use its Markdown output as session context. It includes git state, TODOs, active notes, and the docs index.

## Before a sensitive command

Without an active command hook, check the proposed command first. For example, run `python3 .agents/hooks/guard_commands.py --check 'git push origin fix/example'`. Append `--elevated` if the command needs elevated permissions. The guard uses heuristics and can miss commands. It never executes them. Keep secrets out of arguments and JSON.

| Exit | Decision | Action |
| --- | --- | --- |
| 0 | `allow` | Apply project rules and provider permissions. |
| 1 | `ask` | Defer elevation to the host's approval system. For unresolved input or branch checks, resolve the issue before proceeding. |
| 1 | `force_ask` | Require explicit user approval. Honor existing approval for the same action. |
| 2 | `deny` | Stop. |

For a provider adapter, run `python3 .agents/hooks/guard_commands.py` with a JSON object on stdin. Pass the actual working directory and elevation status.

```json
{"command":"git push origin fix/example","cwd":"/path/to/profilarr","elevated":false}
```

JSON mode always exits 0, including on denial. Read `decision` and `reason` from the JSON response. Map the decision to the host's permission system. An allow decision never overrides host restrictions.

## Context events

Run `python3 .agents/hooks/compaction_alert.py --portable` with JSON on stdin. Supply a stable `session_id` and a writable `state_dir` for deduplication. All other fields are optional. Omit unavailable measurements and never estimate usage.

```json
{"session_id":"example","state_dir":"/path/to/session/state","cwd":"/path/to/profilarr","context_tokens":210000,"checkpoints":0,"turn":8,"turn_delta":12000,"delegated":true}
```

Use the cumulative compaction count for `checkpoints`. Report the completed turn number, its measured token growth, and whether it delegated work together. Pass the returned `messages` array of strings to the session. An empty array needs no action.
