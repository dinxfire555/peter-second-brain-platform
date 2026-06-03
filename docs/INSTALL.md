# Installation Guide

Welcome to the **Peter Second Brain Platform**! 

This guide covers how to set up the platform on your machine, initialize the core engine, and connect it with your preferred AI provider (Claude Code, Gemini CLI, or MCP).

## Prerequisites
1. **Obsidian**: A local markdown editor for viewing your vault.
2. **Python 3.10+**: Required for the rendering engine and synchronization scripts.
3. **Git**: Required to download and safely update the platform.
4. **AI Agent CLI**: Either [Claude Code](https://github.com/anthropics/claude-code) or a compatible Gemini Agent SDK.

## Step 1: Clone the Platform
Do not just download the ZIP. Use `git clone` so you can receive future updates without breaking your custom data.

Open your terminal in the directory where you want your new Obsidian Vault to be:
```bash
git clone https://github.com/USERNAME/Peter-Second-Brain.git MyVault
cd MyVault
```

## Step 2: Open in Obsidian
1. Open Obsidian.
2. Click **Open folder as vault**.
3. Select the `MyVault` folder.

## Step 3: Initialize the Vault Architecture
Now we need to generate the user-specific folders, rules, and configurations.
```bash
python setup.py
```
This script will:
- Read `core/structure_manifest.json` and generate your physical folders (e.g. `01_Inbox`, `10_Projects`).
- Render your AI Rules from `core/rules/templates/` based on `core/defaults.json`.
- Initialize your custom agents into `00_System/Agents/`.

## Step 4: Connecting the AI Agent
For the AI agent to understand your vault, it needs to read the generated `.ai_rules.md` at the root of the vault.
If you use **Claude Code**, simply run `claude` in your terminal at the vault root. The system prompt is already injected via the auto-generated `.claude.md` or system bridge.

## Step 5: Safe Updates (The Upgrade Protocol)
The biggest feature of this platform is **Config-Driven Architecture**. Your personal notes and configurations are safe from engine updates.
To get the latest features and engine improvements:

1. Pull the latest code:
   ```bash
   git pull origin main
   ```
2. Re-render your engine:
   ```bash
   python scripts/sync_engine.py
   ```
This will merge the new template logic with your existing `vault.config.json` without overriding your personal data!

---
Next Step: Read [CUSTOMIZATION.md](CUSTOMIZATION.md) to learn how to add custom Personas and plugins.
