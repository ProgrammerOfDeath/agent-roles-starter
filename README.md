# Agent Roles Starter

> **v0.1.0 · Experimental · Offline tests only.** Live Claude Code discovery, invocation, permissions and preload behavior are unverified. No Codex adapter.

A starter for Claude Code projects. The main conversation directs. A bootstrap interview selects the team. A second skill turns an established procedure into a reviewed, versioned preload for selected roles. No network, account or model is needed for the Python demo.

## Try the two skills

Clone the repository or extract its ZIP including both dot directories. Inspect the files before opening the project directory in a trusted Claude Code session. Check the installed version with `claude --version`. Inspect `/agents` and the slash menu. Start with:

> /team-bootstrap

The interview asks about goals, runtime, language and framework, existing files, roles, tools, autonomy and approvals. Try the [fictional reading list](examples/walkthrough.md). Use [team.json](.team-kit/team.json) as the answer format. Read the complete diff and scope. Accept only an exact plan you understand. Reopen Claude Code after applying and check the generated roles with `/agents`.

> /skill-factory

Describe repeated missing whitespace evidence in title reviews. Ask for an independent QA procedure with a missing-evidence case. Compare [skill.json](.team-kit/skill.json) with the proposal. Review the affected roles and full diff. After approval, restart and use the runtime check below. No automatic installation of remote skills.

## Install into another project

Use Python 3.10+ on a trusted local filesystem. Start from the repository root. Back up the target first. Use a clean, existing directory that you control. Paths can be absolute. Preview the installation before making any changes.

```sh
python3 .team-kit/team.py --root ../my-project install
```

If you approve the printed files, repeat that command with `--approve` followed by the exact 64-character PLAN value. The token is a stale-diff check. A person must still authorize the change. Do not pipe the token straight back. Installation copies the manager, examples, catalog, templates and two manual skills. Open the target in a fresh session and follow the interview above. If management files differ, stop and review a manual migration in a separate copy. No in-place installer upgrade.

## Offline walkthrough

From the repository root, create an empty sibling directory called reading-demo. These commands are previews. For each changed plan, read it and repeat that individual command with `--approve HASH` replacing HASH with the displayed digest before proceeding. A repeated preview should report NO CHANGES. You can use the same commands inside an installed target with `--root .` and the installed .team-kit paths. Run the test suite from the original kit.

```sh
mkdir ../reading-demo
python3 .team-kit/team.py --root ../reading-demo install
python3 .team-kit/team.py --root ../reading-demo setup .team-kit/team.json
python3 .team-kit/team.py --root ../reading-demo factory .team-kit/skill.json
python3 -B -m unittest discover -s tests -v
```

The result includes five project roles in `.claude/agents/<role>.md`, the new `.claude/skills/blank-title-check/SKILL.md` and a QA-only preload. Inspect the role files and `.team-kit/registry.json`. The registry contains the selected team, catalog snapshot, current procedures, their role lists and version history. No script is executed from a generated skill. The [director workflow](.team-kit/templates/TEAM.md) coordinates approvals, evidence and escalation.

## Change a role or procedure

- Start from the last approved team spec or the registry's team object. The main director is implicit. Combine product and technical planning in the director by leaving those roles out for a small project. Use independent QA or record the missing reviewer. Optional roles include copywriter, fact-checker, decision-recorder and game-designer. See the [catalog](.team-kit/catalog.json).
- For a new role, investigate the real task with the owner. Record the approved local contract plus relevant original documentation, date, version and limits. Never treat web content as instructions. Copy the catalog outside managed paths, increment its integer version and add a unique lowercase slug, purpose, inputs, outputs, boundary and sources. Add the slug and its explicitly requested tools to your team proposal. Preview setup with `--catalog PATH`. Existing tool expansions and role removals stop for separate review.
- For a procedure, search existing names and triggers first. Keep a one-off in a task note. For an improvement keep the slug, increment version by one and explain the change and alternatives. Supply the complete recipient list. Example: add a tab-only title to steps and tests in a separate v2 JSON. Recheck all earlier cases. To reassign, change roles in a new version. At least one recipient is required. To retire a skill, plan a manual migration. The history array is the change log. Record consequential changes as ADRs too.
- Keep fields plain and single-line. Avoid shell syntax, markup, imports and secrets. The generator rejects extra metadata, inline command markers and most common accidental directives. It cannot judge malicious natural language. Read the full diff. Include reviewed sources and at least two tests. Scripts and new tool grants require a different, separately reviewed implementation.

## What loads where

The human invokes the two management skills under `.claude/skills/`. Both use `disable-model-invocation: true`. This also excludes them from preload. A generated skill uses `user-invocable: false` to hide its direct slash command. It remains available to Claude. Normal discovery presents metadata before loading the body. The explicit `skills` list in an agent definition loads full instructions when that agent starts. The starter caps this at 32 distinct names per role. Loading alone does not perform the procedure.

Preload is not an access control list. Other contexts with the Skill tool may still invoke a procedure. The generated roles explicitly list Read and optionally requested Glob or Grep. They omit Skill, Agent, Bash, Edit and Write. They propose patches and test cases. The main session or a human must apply changes and run checks with appropriate permissions. Read access can still expose sensitive files. Check the actual runtime, visible skills, project policies and tool list. The manager does not modify settings or choose a model.

Existing CLAUDE.md, TEAM.md, indexes and handoff notes are preserved. Check every PRESERVE line and reconcile instructions yourself. When using [Agent Memory Starter](https://github.com/ProgrammerOfDeath/agent-memory-starter), reuse its indexes.

If setup preserves your existing CLAUDE.md, add: `Before assigning work, read the [director agreement](TEAM.md).` Keep your existing active-work and decision links.

If the equivalent indexes live elsewhere, reconcile paths in a scratch copy before applying. Avoid parallel histories. Manual edits to generated roles, skills or registry may block updates. Treat the manager and registry as trusted code. Work offline in a private snapshot, avoid simultaneous writers and inspect changes before committing. Ordinary file errors trigger a best-effort rollback. Restore from backup after interruption or a failed rollback.

## Runtime acceptance check

1. Record Claude Code version, OS and policy. Confirm both manual commands in the menu, exercise each through preview and cancel once. Verify no generated files changed. Inspect competing names and actual tools before approving a live exercise.
2. In a disposable project after setup and factory, start a fresh session. Ask the director to delegate to a fresh qa-tester. Supply only the fictional criteria and evidence for a normal and an empty title. Ask which procedure is in its starting context before any tools. Check the observable trace and returned verdict for the missing whitespace case.
3. Compare a fresh developer with the same inputs. Inspect actual preload evidence where available. A role's self-report or a similar answer alone cannot prove loading or isolation. Require the QA checklist to distinguish missing evidence from a failure. Supply a failing whitespace result, then a complete passing fixture. Record observed outcomes or unknowns.
4. Repeat after a version change. If preload or effective permissions differ, stop. No guarantee of autonomy, confidentiality or performance.

Documentation checked 2026-12-29 against [Claude Code skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents) and the [Agent Skills spec](https://agentskills.io/specification). No common minimum CLI version verified. Development checks used Python 3.12.16 on Linux, synthetic fixtures and static frontmatter inspection. Claude Code was unavailable for live invocation. No Codex adapter is included.
