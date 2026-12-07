# Install: kmp-adr-writer

This is an **Agent Skill**: a folder with a `SKILL.md`, following the open Agent Skills standard. It works in OpenAI Codex, Claude Code, Gemini CLI, GitHub Copilot (VS Code agent mode, Copilot CLI and the cloud agent) and Cursor.

**Keep the folder name exactly `kmp-adr-writer`.** Several agents only load a skill when the folder name matches the `name` in `SKILL.md`. Copy the whole folder, including `references/`.

| Agent | Just this project | All your projects |
|---|---|---|
| OpenAI Codex | `.agents/skills/kmp-adr-writer/` | `~/.agents/skills/kmp-adr-writer/` |
| Claude Code | `.claude/skills/kmp-adr-writer/` | `~/.claude/skills/kmp-adr-writer/` |
| Gemini CLI | `.gemini/skills/kmp-adr-writer/` (or `.agents/skills/`) | `~/.gemini/skills/kmp-adr-writer/`, or `gemini skills install <folder>` |
| GitHub Copilot | `.github/skills/kmp-adr-writer/` | `~/.copilot/skills/kmp-adr-writer/` |
| Cursor and others | the agent's skills folder, or `.agents/skills/kmp-adr-writer/` | see the agent's docs |

**Example (Codex, all projects):**
```bash
mkdir -p ~/.agents/skills && cp -R kmp-adr-writer ~/.agents/skills/
```
Restart the agent, or reload its skills (Gemini CLI: `/skills reload`). Then ask for what you need, e.g. *"Write an ADR for moving our user ratings from local Room storage to Firestore sync with offline support."*. The agent picks the skill from its description, and in most agents you can also call it by name.

If your agent has no skills support, open `SKILL.md` and paste it in as instructions, and keep the `references/` files reachable in the project.
