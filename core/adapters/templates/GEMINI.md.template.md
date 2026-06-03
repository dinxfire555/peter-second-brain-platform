# Obsidian Dashboard & CLI Workspace

This directory is an **Obsidian Vault** designed to serve as a centralized workspace for development and AI agent interaction. It is configured to integrate terminal environments directly within the Obsidian UI, allowing for a seamless transition between note-taking, documentation review, and command-line execution.

## Directory Overview

This is a **Non-Code Project** (Obsidian Vault). It currently functions as a configuration hub for a specialized Obsidian setup rather than a collection of notes.

- **Purpose:** To provide an integrated environment for CLI-based development and AI collaboration.
- **Key Features:**
    - Integrated Terminal: Uses the `terminal` plugin to run shells (CMD, PowerShell, Bash, etc.) inside Obsidian.
    - Automation: Includes the `templater-obsidian` plugin for note and workflow automation.
    - AI Integration: Often used alongside AI agents (e.g., Gemini CLI, Claude Code) for assisted coding and research.

## Key Files & Folders

- **`.obsidian/`**: The core configuration directory for this vault.
    - **`app.json`**: Global Obsidian settings (e.g., link updating, file handling).
    - **`community-plugins.json`**: Lists the active plugins: `terminal` and `templater-obsidian`.
    - **`workspace.json`**: Persists the UI layout, including open terminal instances and web views.
    - **`plugins/`**: Contains the source and data for installed community plugins.
- **`GEMINI.md`**: This file, providing context and instructions for AI agents.

## Usage

1.  **Open in Obsidian:** Point the Obsidian application to this directory to load the vault.
2.  **Terminal Access:** Use the terminal plugin's commands (via the Command Palette, `Ctrl+P`) to open new terminal instances.
3.  **Documentation:** The workspace is often configured with web views or documentation files (like this one) to provide context while working in the terminal.

## AWF Command Mappings

| Command | Workflow File | Mô tả |
|---------|--------------|-------|
| `/graph-sync` | `~/.gemini/antigravity/global_workflows/graph-sync.md` | 🌐 Tự động đan kết nơ-ron tri thức và tạo MOC |
| `/research` | `~/.gemini/antigravity/global_workflows/research.md` | 🔍 Nghiên cứu sâu & Đối chiếu Internet (Live Pulse) |
| `/Peter` | `~/.gemini/antigravity/global_workflows/peter.md` | 🧠 Central Cognitive Router (Tổng đài định tuyến nhận thức 3 tầng) |

## Development Context

While this is a non-code project, it is used to manage and interact with code projects via the integrated terminals. AI agents should respect the Obsidian configuration and avoid modifying the `.obsidian` folder unless specifically requested to adjust vault settings.
