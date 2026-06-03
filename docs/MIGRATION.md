# MIGRATION GUIDE: Upgrading to Platform v1.0

This guide is for existing users of the Peter Second Brain (or earlier generic iterations) who want to upgrade to the new **Config-Driven Architecture (v1.0)** without losing their personal agents, states, and runtime logic.

## The Big Change

In version 1.0, the monolithic `brain.json` has been broken down to improve performance, maintainability, and security:
1. **`vault.config.json`**: Centralizes user configurations (e.g., paths, language, theme).
2. **`.brain/brain.data.json`**: Holds runtime states (session metrics, tokens, logs).
3. **`00_System/Agents/registry.json`**: The canonical registry of AI Personas.
4. **`core/brain.template.json`**: The template storing Universal Knowledge & Gotchas.

## Automated Migration (Recommended & Mandatory)

We have provided a migration script that handles the entire parsing process automatically. 

**Pre-requisites:**
Ensure your legacy `brain.json` is located either in the root of your vault or inside the `.brain/` folder.

**Steps:**

### Step 1: Backup (Optional but recommended)
Zip your vault or simply ensure you have a backup of `brain.json` just in case.

### Step 2: Run the Migration Script
Open a terminal at the root of your vault and execute:
```bash
python scripts/migrate_v1.py
```

**Expected Output:**
```
=== Peter Platform v1.0 Migration Tool ===
✅ Found legacy brain.json at: brain.json
✅ Created vault.config.json (User configs)
✅ Created .brain/brain.data.json (Runtime state)
✅ Created 00_System/Agents/registry.json (Agents)
✅ Created core/brain.template.json (Knowledge & Gotchas)
✅ Backed up legacy brain.json to brain.json.bak_v1_migration

🎉 Migration completed successfully! Your Vault is now v1.0 compliant.
```

### Step 3: Verify the generated files
Open Obsidian and quickly check the newly created JSON files to ensure your data is intact:
- Check `vault.config.json` to see if your paths are mapped.
- Check `00_System/Agents/registry.json` for your custom agents.

## Breaking Changes to be Aware of
- The `brain.json` file is no longer used by the engine. It has been renamed to `.bak_v1_migration` to prevent conflict.
- `.ai_action_rules.md` is now generated into the root of the vault by default (based on `vault.config.json`).
- If you have custom plugins, you will need to register them in `plugins/` rather than jamming them into the core loop.

If you encounter issues, you can always revert the rename of `brain.json.bak_v1_migration` back to `brain.json` and report a bug on GitHub.
