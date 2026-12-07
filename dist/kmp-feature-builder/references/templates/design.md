# Design: <Feature or app name>

- **Spec:** ./spec.md
- **ADR:** <path to ADR, or "none — no architecturally significant decision">

## Approach
<One paragraph: the chosen approach and why it fits the existing architecture.>

## Architecture fit
- **Layers touched:** <ui / viewmodel / domain / data / platform / server>
- **Existing code reused:** `<path>` — <what it provides>
- **New modules/files:** `<path>` — <responsibility>

## Data model & contracts
<New/changed entities, DB migrations, API endpoints, DTOs. Include migration plan if schema changes.>

## State & navigation
<Screen state shape, events, navigation routes, deep links.>

## Platform-specific work
| Concern | Android | iOS |
|---------|---------|-----|

## Risks
| Risk | Mitigation |
|------|-----------|

## Test strategy
- Unit: <what>
- UI/instrumented: <what>
- Manual check: <what>
