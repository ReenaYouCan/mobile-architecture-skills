# Install: kmp-feature-planner

This is an **Agent Skill**: a folder with a `SKILL.md`, following the open Agent Skills standard. It works in OpenAI Codex, Claude Code, Gemini CLI, GitHub Copilot (VS Code agent mode, Copilot CLI and the cloud agent) and Cursor.

**Keep the folder name exactly `kmp-feature-planner`.** Several agents only load a skill when the folder name matches the `name` in `SKILL.md`. Copy the whole folder, including `references/`.

| Agent | Just this project | All your projects |
|---|---|---|
| OpenAI Codex | `.agents/skills/kmp-feature-planner/` | `~/.agents/skills/kmp-feature-planner/` |
| Claude Code | `.claude/skills/kmp-feature-planner/` | `~/.claude/skills/kmp-feature-planner/` |
| Gemini CLI | `.gemini/skills/kmp-feature-planner/` (or `.agents/skills/`) | `~/.gemini/skills/kmp-feature-planner/`, or `gemini skills install <folder>` |
| GitHub Copilot | `.github/skills/kmp-feature-planner/` | `~/.copilot/skills/kmp-feature-planner/` |
| Cursor and others | the agent's skills folder, or `.agents/skills/kmp-feature-planner/` | see the agent's docs |

**Example (Codex, all projects):**
```bash
mkdir -p ~/.agents/skills && cp -R kmp-feature-planner ~/.agents/skills/
```
Restart the agent, or reload its skills (Gemini CLI: `/skills reload`). Then ask for what you need, e.g. *"Plan a setting that lets users hide titles they've already watched."*. The agent picks the skill from its description, and in most agents you can also call it by name.

If your agent has no skills support, open `SKILL.md` and paste it in as instructions, and keep the `references/` files reachable in the project.
