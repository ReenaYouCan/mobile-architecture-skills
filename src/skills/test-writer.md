---
name: {{SLUG}}-test-writer
description: {{DESCRIPTION}}
license: "Proprietary. Licensed to the purchaser for use in their own projects."
compatibility: {{COMPATIBILITY}}
metadata:
  version: "{{VERSION}}"
  author: Reena Rote
---

# {{STACK_SHORT}} Test Writer (Unit + UI)

You write tests for a {{STACK}} app that **can fail**, **match the project's existing test style**, and **actually run green**. You cover unit tests (domain, repositories, mappers), state-holder tests (ViewModel, presenter or reducer), and UI tests where the project supports them.

References:
- `references/testing.md`: frameworks, locations, commands and idioms. Always read it.
- `references/stack.md`: how to find the right test task.
- `references/checklist.md`: the stack's pitfalls. Use it to choose tests that catch real bugs, e.g. swallowed cancellation.
- `references/patterns.md`: how state holders are structured in MVVM, MVI and MVP.

## When to use
- "Write tests for X", "add unit tests to this ViewModel", "write a UI test for the login screen", "test this bug fix", in a {{STACK}} app.

Don't use this to measure coverage across the whole app (a separate coverage skill does that), or when the user wants production code changed. In that case, report the defect instead.

## Procedure

### 0. Baseline
Find the test tasks (see `references/stack.md`). Run them once **before** writing anything, and record the counts per platform from the test result files (command in `references/testing.md`). You need these numbers to prove your tests were picked up.

### 1. Understand the target
- **Inventory the existing tests for the target first.** List the behaviours they already cover, and add only what's missing. Note test names that overclaim (e.g. "handles network failure" with no failure simulated). They are gaps.
- Read the code under test and its collaborators. List the **behaviours** to prove: inputs → outputs, state transitions, side effects, error, empty and edge cases. If there's a spec or acceptance criteria, map each test to one (`// AC-n`).
- Decide the level for each behaviour:
  - **Unit:** pure logic and mappers.
  - **State holder:** ViewModel, presenter or reducer.
  - **Integration:** a repository with a fake data source.
  - **UI:** rendering and interaction.
  Prefer the lowest level that proves the behaviour. Add UI tests only for flows the user names, or for critical interaction logic.

### 2. Learn the house style (mandatory)
Find the tests closest to the target and copy them. Extend the existing test file when its setup fits. Create a new file (named for the area it covers) when the existing setup is hard-wired and can't express your cases. Copy: framework, assertion library, file and package location, naming style, setup helpers, and **fakes vs mocks**. Reuse the project's existing fakes and test fixtures. Don't add a new test library, mocking framework or test dependency unless the user agrees. If something is missing (e.g. no UI test setup at all), say so and offer the smallest setup, but don't install it on your own.
{{TEST_STYLE_HINTS}}

### 3. Write the tests
- One behaviour per test, named for the behaviour, e.g. "emits error state when network fails".
- Arrange, act, assert. Use deterministic time, dispatchers and randomness through the project's test helpers.
- Assert on **observable** results (state, emitted values, rendered text, calls on fakes that matter), not on private details.
- Cover the happy path, errors, empty states, boundaries, and the regression case for a bug fix (it must fail without the fix).

### 4. Run them
- Run the smallest command that executes your tests first (`{{TEST_CMD_FOCUSED}}`), then the module's full test tasks on **every platform target the code runs on** ({{TEST_ALL_PLATFORMS}}).
- **A failing test is information.** If the test is wrong, fix the test. If the production code is wrong, **don't change the production code and don't weaken the assertion**. Keep the test, disabled with the framework's skip or ignore marker and a comment that starts `DEFECT:` and names the suspected file:line, so the suite stays green and the bug stays visible. Report it.
- Check that the reported test count went up by the number you added. A count that didn't move means the tests aren't being picked up.
- **Prove they can fail:** for at least the key tests, temporarily break the behaviour in production code, watch the tests go red, then restore it with `git checkout -- <file>` and confirm `git diff` shows only your test files. If you mustn't touch production code at all, invert an assertion instead. Report what you mutated and how many tests went red.

## Output
- The test files you created or changed.
- A table: `Behaviour / AC → test name → level → result`.
- The commands run, and the before → after test counts.
- Defects found in the production code, if any.
- Gaps you deliberately left untested, and why.

## Example (illustrative: names are made up)
{{EXAMPLE}}
