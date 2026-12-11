# Agent Guidelines: Code

Additions to [AGENT-BASE.md](AGENT-BASE.md) for projects with code. The base rules still
apply; these make them concrete.

## Tests come first

Rule 3 for code: write a test that fails for the right reason, then make it pass.

- A bug fix starts with a test that reproduces the bug.
- Test behaviour a user or caller would notice, not internal details.
- Before saying it works, run it the way it will be used: all the parts together (a page with its script, a client against the real server), and a web page in a real browser. Tests of each part alone don't show that the parts are connected.
- Skipping tests is allowed for throwaway spikes. Say so explicitly and note that tests are owed.

## Look up interfaces, don't guess them

Rule 2 for code: read the actual function signatures, data shapes and module boundaries
before calling or changing them. If the source isn't available, say what you assumed.

## Let errors surface

Rule 5 for code: no `try`/`except` or `catch` blocks that swallow errors, and no fallback
values nobody asked for. If a fallback would help, propose it and let the owner decide.

## Clean up only what you caused

Rule 6 for code: remove imports, variables and functions that *your* change left unused.
Leave pre-existing dead code alone and mention it.

## Keep the diff reviewable

A reviewer should be able to tell from the diff alone what changed and why. Separate
refactoring from behaviour changes, and don't mix formatting into either.

## Keep shell commands short and plain

Edit files with the editor tool (Edit or Write), not with a script pasted into the command. Run git as short, separate commands (`git add`, `git commit`, `git push`), not chained after a heredoc or inside a script. Put logic that has more than a few lines into a script file that can be read and tested, and run it with one short command.

A check that runs before a command (a permission prompt, a hook that asks before a push to a public repo) can only read the command text. A long heredoc with quotes can make that text unparseable, and a push hidden inside a script cannot be checked at all, so the check either asks for nothing or asks every time. Short plain commands keep the check accurate.
