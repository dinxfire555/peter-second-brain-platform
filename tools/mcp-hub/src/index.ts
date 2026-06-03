import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import * as fs from "fs";
import * as path from "path";
import { fileURLToPath } from "url";
import { validateConfig } from "./config_validator.js";
import { HubManager } from "./hub_manager.js";
import { registerTools } from "./tools.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function main() {
  console.error("[Hub] Starting MCP-Hub Gateway...");

  // 1. Double Validation Lock File (Issue 10)
  const lockPath = path.join(__dirname, "..", "hub.lock");
  fs.writeFileSync(lockPath, JSON.stringify({
    pid: process.pid,
    startedAt: new Date().toISOString()
  }));

  // 2. Read and Validate Config (Issue 12)
  const configPath = path.join(__dirname, "..", "hub_config.json");
  if (!fs.existsSync(configPath)) {
    console.error(`[Hub] Missing hub_config.json at ${configPath}`);
    process.exit(1);
  }
  
  let rawConfig;
  try {
    rawConfig = JSON.parse(fs.readFileSync(configPath, "utf-8"));
  } catch(e) {
    console.error("[Hub] Failed to parse hub_config.json:", e);
    process.exit(1);
  }

  const config = validateConfig(rawConfig);

  // 3. Initialize Hub Manager (Client connections)
  const hubManager = new HubManager(config);
  // Issue 16: Don't await here to avoid Antigravity initialization timeout
  hubManager.connectAll().catch(err => {
    console.error("[Hub] Background connection warning:", err);
  });

  // 4. Initialize Server (Listen to Antigravity)
  const server = new McpServer({
    name: "MCP-Hub-Gateway",
    version: "1.0.0"
  });

  // 5. Register Tools
  registerTools(server, hubManager);

  // 6. Connect Server to Stdio
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("[Hub] Gateway is ready and listening on stdio.");

  // 7. Graceful Shutdown (Issue 10)
  const cleanup = async () => {
    console.error("\n[Hub] Shutting down...");
    await hubManager.disconnectAll();
    try {
        fs.rmSync(lockPath, { force: true });
    } catch(e) {}
    process.exit(0);
  };

  process.on('SIGINT', cleanup);
  process.on('SIGTERM', cleanup);
  process.on('exit', () => {
    hubManager.disconnectAllSync();
    try {
        fs.rmSync(lockPath, { force: true });
    } catch(e) {}
  });
}

main().catch(err => {
  console.error("[Hub] Fatal error:", err);
  process.exit(1);
});
