# Agent Patterns — Status
_Last updated: 2026-11-09 · Project state: **active**_

Current state only; history is in the git log.

## State

| What | Now |
|---|---|
| Published | Base rules (`AGENT-BASE.md`, 13 rules; `AGENT-CODING.md`), three loops (research, experiment, triage; the experiment loop got an adversarial-panel verdict as a quality signal 2026-10-09), `MULTI-AGENT-COMPAT.md`. Rule 13 (commit and push risk follows visibility) added 2026-09-28, the question test in rule 1 on 2026-10-22, short drafted messages under rule 10 on 2026-10-07. Issues and PRs are closed |
| Where the hook and scripts live | Since 2026-10-16 in the private `workspace-engine/plugin/harness/` (session hook, rule audit, judgment drift check, reply-label and question-count Stop hooks, user-message extraction, token ledger, `sync-agent-base.py`). `scripts/` here is a frozen copy as of 2026-10-09, left so older sessions keep working (per the 10-16 handover); `inbox.local.conf` is no longer read |
| Open | Copies of the base in other repos are kept current with `sync-agent-base.py` (dry run 2026-11-09: all up to date except `AI-first-PM-workflow`, which has local edits and is a retrospective test case). Whether to delete the frozen scripts here or keep them as a public example is undecided |

## Next

| Action | Why |
|---|---|
| Write a pipeline loop (many objects, one table, an explicit next action per row) once a second project uses that shape | One project is not yet a pattern |
