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

Reference: `references/testing.md` (frameworks, locations, commands and idioms for this stack).

## When to use
- "Write tests for X", "add unit tests to this ViewModel", "write a UI test for the login screen", "test this bug fix", in a {{STACK}} app.

Don't use this to measure coverage across the whole app (use the Code Coverage skill), or when the user wants production code changed. In that case, report the defect instead.

## Procedure

### 1. Understand the target
- Read the code under test and its collaborators. List the **behaviours** to prove: inputs → outputs, state transitions, side effects, error, empty and edge cases. If there's a spec or acceptance criteria, map each test to one (`// AC-n`).
- Decide the level for each behaviour:
  - **Unit:** pure logic and mappers.
  - **State holder:** ViewModel, presenter or reducer.
  - **Integration:** a repository with a fake data source.
  - **UI:** rendering and interaction.
  Prefer the lowest level that proves the behaviour. Add UI tests only for flows the user names, or for critical interaction logic.

### 2. Learn the house style (mandatory)
Find the tests closest to the target and copy them: framework, assertion library, file and package location, naming style, setup helpers, and **fakes vs mocks**. Reuse the project's existing fakes and test fixtures. Don't add a new test library, mocking framework or test dependency unless the user agrees. If something is missing (e.g. no UI test setup at all), say so and offer the smallest setup, but don't install it on your own.
{{TEST_STYLE_HINTS}}

### 3. Write the tests
- One behaviour per test, named for the behaviour, e.g. "emits error state when network fails".
- Arrange, act, assert. Use deterministic time, dispatchers and randomness through the project's test helpers.
- Assert on **observable** results (state, emitted values, rendered text, calls on fakes that matter), not on private details.
- Cover the happy path, errors, empty states, boundaries, and the regression case for a bug fix (it must fail without the fix).

### 4. Run them
- Run the smallest command that executes your tests first (`{{TEST_CMD_FOCUSED}}`), then the module's full test task.
- **A failing test is information.** If the test is wrong, fix the test. If the production code is wrong, **don't change the production code and don't weaken the assertion**. Report it as a defect, with the failing assertion and the suspected file:line.
- Check that the reported test count went up by the number you added. A count that didn't move means the tests aren't being picked up.
- **Prove they can fail:** for at least the key tests, briefly break the behaviour (or invert an assertion), watch the test fail, then restore it. Mention that you did this.

## Output
- The test files you created or changed.
- A table: `Behaviour / AC → test name → level → result`.
- The commands run, and the before → after test counts.
- Defects found in the production code, if any.
- Gaps you deliberately left untested, and why.

## Example (illustrative: names are made up)
{{EXAMPLE}}
