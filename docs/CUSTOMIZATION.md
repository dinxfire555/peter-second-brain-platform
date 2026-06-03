# Customization Guide

The Peter Second Brain Platform is designed to be highly modular. You can inject your own rules, agents, and MCP server integrations without modifying the core engine files.

## 1. Modifying Vault Config
Your main configuration file is `vault.config.json` (generated at the root of your vault after running setup).
- **Changing Folder Paths**: If you want your inbox to be named `0_Intake` instead of `01_Inbox`, update the `paths` dictionary in `vault.config.json` and run `python scripts/sync_engine.py`.
- **Changing Language**: Set `language: "en"` or `language: "vi"` to change the default template language.

## 2. Adding Custom Personas / Agents
You don't need to touch the core rules to add a custom agent. 
Instead, add your agent to `00_System/Agents/registry.json`.

```json
{
  "My_Dev_Agent": {
    "role": "Senior Frontend Developer",
    "description": "Helps me write React and Vue code",
    "system_prompt": "You are a senior frontend developer...",
    "tools": ["mcp-github", "mcp-npm"]
  }
}
```
Run `python scripts/sync_engine.py`. The system will automatically update the `Intent_Map.md` and AI Rules to recognize your new agent.

## 3. Creating Plugins
If you have a complex workflow (e.g. an automated blog publisher or a specific compliance checker), you can create a Plugin.
1. Create a folder in `plugins/`, e.g., `plugins/my-blog/`.
2. Add a `plugin.config.json` file inside it.
3. Define your rules in `plugins/my-blog/rules/`.
4. When you run `sync_engine.py`, your custom rules will be safely injected into the global `.ai_rules.md`!

See `plugins/_example/` for a full boilerplate.

## 4. Editing Universal Gotchas
To add universal knowledge or gotchas (rules the AI must always remember), edit `core/brain.template.json`. Add your items to the `"gotchas"` array. They will be rendered into the agent's context upon the next sync.
