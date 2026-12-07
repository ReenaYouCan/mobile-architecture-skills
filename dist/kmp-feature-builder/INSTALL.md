# Install: kmp-feature-builder

This is an **Agent Skill**: a folder with a `SKILL.md`, following the open Agent Skills standard. It works in OpenAI Codex, Claude Code, Gemini CLI, GitHub Copilot (VS Code agent mode, Copilot CLI and the cloud agent) and Cursor.

**Keep the folder name exactly `kmp-feature-builder`.** Several agents only load a skill when the folder name matches the `name` in `SKILL.md`. Copy the whole folder, including `references/`.

| Agent | Just this project | All your projects |
|---|---|---|
| OpenAI Codex | `.agents/skills/kmp-feature-builder/` | `~/.agents/skills/kmp-feature-builder/` |
| Claude Code | `.claude/skills/kmp-feature-builder/` | `~/.claude/skills/kmp-feature-builder/` |
| Gemini CLI | `.gemini/skills/kmp-feature-builder/` (or `.agents/skills/`) | `~/.gemini/skills/kmp-feature-builder/`, or `gemini skills install <folder>` |
| GitHub Copilot | `.github/skills/kmp-feature-builder/` | `~/.copilot/skills/kmp-feature-builder/` |
| Cursor and others | the agent's skills folder, or `.agents/skills/kmp-feature-builder/` | see the agent's docs |

**Example (Codex, all projects):**
```bash
mkdir -p ~/.agents/skills && cp -R kmp-feature-builder ~/.agents/skills/
```
Restart the agent, or reload its skills (Gemini CLI: `/skills reload`). Then ask for what you need, e.g. *"Add a 'Hide watched titles' switch to Settings that stays in sync with the home screen filters."*. The agent picks the skill from its description, and in most agents you can also call it by name.

If your agent has no skills support, open `SKILL.md` and paste it in as instructions, and keep the `references/` files reachable in the project.
