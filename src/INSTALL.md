# Install: {{NAME}}

This is an **Agent Skill**: a folder with a `SKILL.md`, following the open Agent Skills standard. It works in OpenAI Codex, Claude Code, Gemini CLI, GitHub Copilot (VS Code agent mode, Copilot CLI and the cloud agent) and Cursor.

**Keep the folder name exactly `{{NAME}}`.** Several agents only load a skill when the folder name matches the `name` in `SKILL.md`. Copy the whole folder, including `references/`.

| Agent | Just this project | All your projects |
|---|---|---|
| OpenAI Codex | `.agents/skills/{{NAME}}/` | `~/.agents/skills/{{NAME}}/` |
| Claude Code | `.claude/skills/{{NAME}}/` | `~/.claude/skills/{{NAME}}/` |
| Gemini CLI | `.gemini/skills/{{NAME}}/` (or `.agents/skills/`) | `~/.gemini/skills/{{NAME}}/`, or `gemini skills install <folder>` |
| GitHub Copilot | `.github/skills/{{NAME}}/` | `~/.copilot/skills/{{NAME}}/` |
| Cursor and others | the agent's skills folder, or `.agents/skills/{{NAME}}/` | see the agent's docs |

**Example (Codex, all projects):**
```bash
mkdir -p ~/.agents/skills && cp -R {{NAME}} ~/.agents/skills/
```
Restart the agent, or reload its skills (Gemini CLI: `/skills reload`). Then ask for what you need, e.g. *"{{SAMPLE}}"*. The agent picks the skill from its description, and in most agents you can also call it by name.

If your agent has no skills support, open `SKILL.md` and paste it in as instructions, and keep the `references/` files reachable in the project.
