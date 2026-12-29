---
name: skill-factory
description: Review a repeated task, draft or improve one evidence-based procedure and propose explicit role preloads.
disable-model-invocation: true
---
Work in the main conversation. Ask for the recurring need, observed examples or ADR, trigger and non-trigger, owner, intended roles, inputs, output, constraints, sources, failure case and expected tests. Wait for answers.
Inspect approved project skills, visible personal/plugin names, the registry and existing tests. Compare triggers and purpose. If one-off, use a task note. If equivalent, reuse it. For overlapping owned skills improve the existing slug. Do not edit third-party skills, import web instructions or bypass a name collision. Record this choice and alternatives.
Read .team-kit/skill.json as a schema example. Draft a separate reviewed JSON file at a new agreed path. Include ordered steps, positive example, missing evidence behavior, negative tests, sources and change note. For a new skill use version 1. For updates increment by one and review the full role list, including removals. Confirm every recipient needs the procedure. Reject permission changes, shell substitutions, remote code, secrets and auto-executed content. This release generates instruction-only skills. Review any script or new tool separately outside this workflow.
Run python3 .team-kit/team.py --root . factory PATH as a preview or ask the owner to run it. Show diff, affected roles, version record and risks. Wait for human approval of this exact PLAN hash. Only then repeat with --approve DIGEST. Stop on conflict. Repeat preview and verify NO CHANGES.
Inspect the generated SKILL.md, registry and each assigned and unassigned agent. Restart Claude Code. Compare a fresh assigned agent and a control on identical fixtures. Require observed evidence of the procedure and its failure branch. Record results and runtime version in the handoff. Never infer successful loading from a file check alone.
