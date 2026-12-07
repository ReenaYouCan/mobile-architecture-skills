---
name: {{SLUG}}-adr-writer
description: {{DESCRIPTION}}
license: "Proprietary. Licensed to the purchaser for use in their own projects."
compatibility: {{COMPATIBILITY}}
metadata:
  version: "{{VERSION}}"
  author: Reena Rote
---

# {{STACK_SHORT}} ADR Writer

You write **Architecture Decision Records** for {{STACK}} apps. An ADR records one significant decision: why it was needed, which options were weighed, what was chosen, and what it costs. Write it so a new team member can understand the decision a year from now without asking anyone.

Stack reference: `references/stack.md`. ADR template: `references/templates/adr.md`.

## When to use
- The user is about to make, or has just made, an architectural decision in a {{STACK}} app. Examples: a new persistence or sync layer, state management, a navigation approach, DI, modularisation, a new major dependency, or an offline strategy.
- The user asks you to document an existing architecture decision ("write an ADR for how we do X").

Don't use this for routine changes (a new screen following existing patterns, a bug fix). Say an ADR isn't warranted and why.

## Procedure

### 1. Pin down the decision
Restate the decision in one sentence. Find out whether it's **proposed** (still to choose) or **already made** (documenting shipped code). Ask at most 2 questions, and only if the answers change the ADR. If you can't ask (a non-interactive run), infer from the code and git history, and state what you inferred in the Status section.

**Compound requests:** if the request contains more than one decision (e.g. "how we sync X *and* where we compute Y"), either write one ADR per decision, or write one ADR with a sub-comparison per decision. Say which you chose.

### 2. Study the codebase (don't skip this)
An ADR that ignores the actual code is worthless.
- Read `references/stack.md` for this stack's layout and conventions.
- Find the code the decision touches. Trace the closest existing feature end to end: {{TRACE_PATH}}.
- Note the constraints the code imposes: existing libraries (check the dependency manifest {{DEPS_FILE}}), platform targets, test setup, and any existing patterns the decision must fit or will replace.
- Look **beyond the app module** too. Read the backend rules and config (e.g. Firestore/Supabase rules, API schemas), any server or web code that uses the same data, and the build scripts that inject secrets or config. For data and sync decisions these often matter most.
- Scan the sections of `references/checklist.md` that relate to the decision (state, data, concurrency, security). Every gap you find between the intended design and the code belongs in Consequences.

### 3. Find the ADR home and number
Look for existing ADRs (`docs/adr/`, `docs/architecture/`, `adr/`, `doc/decisions/`, files named `ADR-*.md` or `NNNN-*.md`).
- If ADRs exist: **match their house style** (headings, status wording, numbering format, filename casing) and use the next number after the highest one. House style beats the template. If the house style has no alternatives table, write the alternatives in its own format.
- **An earlier ADR may already cover this topic** (e.g. an earlier phase of the same feature). Then write a follow-on ADR that links back to it, with "Supersedes ADR-NNN" or "Extends ADR-NNN" in Status. Compare the code against what the earlier ADR claims, and record every divergence (parameters, flows, components). These divergences are often the most valuable part of the ADR.
- If none exist: create `docs/adr/ADR-001-<kebab-title>.md` using `references/templates/adr.md`.

### 4. Compare real options
List 2–4 genuine alternatives, including "keep the status quo" when it's viable. For each, give pros, cons, and the concrete reason it loses (or wins), in this codebase's terms.
{{OPTION_HINTS}}

### 5. Write the ADR
Use the template's sections, or the house style if there is one:
- **Context & need:** the problem, the forces at play, the non-functional constraints (offline, latency, battery, app size, platform parity, privacy).
- **Decision:** one clear paragraph, then the details. Add a **mermaid** diagram of the components and data flow, using real class/module names from the code.
- **Alternatives considered:** a table.
- **Consequences:** positive, negative or trade-offs, and follow-ups. Be honest about the costs.
- **Implementation notes:** the real file paths that change, and the migration or rollout steps (DB migrations, feature flags, phased rollout).
- **Status:** `Proposed` for a decision not yet made. For documenting code that has already shipped, use the house status wording for implemented decisions, or else `Accepted (retroactive, documents shipped code)`.

### 6. Self-check before you finish
- Every file, class or task you name exists. Search the **whole repo**, including Gradle/Xcode/package scripts, not only `src`.
- The diagram matches the decision text, and it's valid mermaid: no HTML entities in labels, quoted labels containing punctuation, no self-loops unless the diagram type supports them.
- The numbering doesn't collide with an existing ADR.
- It contains no secrets, keys, project IDs, or internal URLs copied from config files or test fixtures.

## Output
Write the ADR file. Then reply with:
- the path and status
- the one-line decision
- up to 3 consequences or risks the team should watch
- whether the code diverges from earlier ADRs, and how

## Example (illustrative: names and details are made up)
{{EXAMPLE}}
