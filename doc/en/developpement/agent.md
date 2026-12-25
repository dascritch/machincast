# Coding agent

[Development guide](README.md) › Coding agent

This page is meant for whoever develops MachinCast with a coding agent, Claude Code first of all ([#991](https://github.com/dascritch/machincast/issues/991)). It says what the repository gives the agent, what stays on each computer, and how to maintain it. The computer is first installed by `./install.sh --dev` ([Development computer](poste.md)).

## What the repository gives the agent

| File | What it contains |
| --- | --- |
| [`AGENTS.md`](../../../AGENTS.md) | The everyday commands, the rule to read depending on the code modified, what is not to be opened, and the imperatives. The agent loads it at each session: 6 KB at most. |
| [`CLAUDE.md`](../../../CLAUDE.md) | One line, `@AGENTS.md`, through which Claude Code loads it. `.cursorrules` and `.github/copilot-instructions.md` send Cursor and Copilot there. |
| [`doc/fr/regles`](../regles/developpement.md) | The text of the rules, one page per subject. The agent only opens the one of the code it modifies. |
| [`doc/fr/spec.md`](../spec.md) | The table of contents of the specification, which has one page per chapter or per screen. |

A new instruction is written in the rule of its subject. `AGENTS.md` only receives a line and a link, and only if forgetting it is costly: beyond 6 KB, a scenario fails.

## What stays on each computer

| File | What it contains |
| --- | --- |
| `.claude/settings.local.json` | The settings of Claude Code for this repository, including the permissions already given. |
| `CLAUDE.local.md` | Personal instructions for this repository, loaded with those of `AGENTS.md`. |
| `.claude/worktrees/` | The working copies of the [parallel sessions](#working-in-parallel). |
| `.code-review-graph/` | The [graph of the code](#code-review-graph-optional), if it is installed: about 90 MB. |
| `~/.claude/` and `~/.claude.json` | The configuration of Claude Code for the account: settings, MCP servers, and the memory that Claude writes itself about each project. |

Git ignores the first four. The repository has neither `.claude/settings.json` nor `.mcp.json`, which Claude Code would share between all the computers: adding one goes through a ticket.

## Measuring the context

What the agent loads before the first question is read in a new session, opened at the root of the repository:

```
/context
```

The command gives the share of each category and the instruction files loaded; in full screen, `/context all` details them.

- **The instructions and the memory**: `AGENTS.md`, the same for everyone, then what belongs to the computer, `CLAUDE.local.md`, `~/.claude/CLAUDE.md` and the memory of Claude. `/memory` opens them.
- **The MCP servers**: their tools, see below.

The measurement is done again after a change of `AGENTS.md` or the addition of an MCP server. It is noted in the ticket with the version of Claude Code, `claude --version`.

## MCP servers

MachinCast requires none. Each server adds to the context at least the names of its tools, even if it is not used: `/mcp` lists those of the session, and can turn one off for this repository only.

### code-review-graph, optional

[code-review-graph](https://github.com/tirth8205/code-review-graph) builds a graph of the code: what calls what, which tests cover what. The agent queries it instead of opening the files one by one. It is useful to review a PR or to refactor; a small ticket does without it. Everything is computed on the computer.

```bash
sudo apt install pipx
pipx ensurepath                      # then open a new terminal
pipx install code-review-graph
cd <directory of MachinCast>
code-review-graph build              # half a minute
claude mcp add code-review-graph -- code-review-graph serve
claude mcp list                      # code-review-graph: « Connected »
```

`claude mcp add` registers the server in `~/.claude.json`, for this repository and this account. **Do not run `code-review-graph install`**, which its documentation suggests: this command adds some forty lines to `CLAUDE.md`, hence to each session of the whole team, and writes `.mcp.json`, `.claude/settings.json` and git hooks.

The graph does not follow the code by itself. From the root of the repository:

```bash
code-review-graph status             # the commit of the graph
code-review-graph update             # after a git pull or a change of branch: the changed files
code-review-graph build              # after an update of the tool: rebuild everything
```

To get rid of it: `claude mcp remove code-review-graph`, `pipx uninstall code-review-graph`, then delete `.code-review-graph/`.

## Working in parallel

Two sessions that modify the same directory get in each other's way. A git *worktree* gives each one its working copy and its branch. Create it with git, and not with `claude --worktree`, which would start from `main`: a ticket starts from `preprod` ([Branches](../regles/developpement.md#branches)).

```bash
git fetch
git worktree add .claude/worktrees/123 -b dev/123-subject origin/preprod
cd .claude/worktrees/123
python3 -m venv .venv
.venv/bin/pip install --constraint constraints.txt --editable ".[dev]"
claude
```

- **One `.venv` per worktree**: that of the repository would run the tests on the code of the repository, and not on that of the worktree, since MachinCast is installed there in editable mode.
- **One test suite at a time**: all the worktrees share the test database, which the scenarios empty. To run two of them, give one its own database, through `MACHINCAST_CONFIG_TEST` ([Development computer](poste.md)).

To review a PR, `claude --worktree <address of the PR>` opens a session on its code.

### Removing the finished worktrees

A worktree is removed when its PR is closed or merged, from the root of the repository:

```bash
git fetch --prune
git worktree list
gh pr view dev/123-subject --json state   # MERGED or CLOSED; or look at the PR on GitHub
git worktree remove .claude/worktrees/123
git branch -D dev/123-subject
```

`git worktree remove` also deletes the `.venv` and the other ignored files. It refuses if modifications or new files remain: commit them or discard them first. If git says that the worktree is locked by a finished session, `git worktree unlock .claude/worktrees/123` frees it. `git worktree prune` forgets those whose directory was deleted by hand.
