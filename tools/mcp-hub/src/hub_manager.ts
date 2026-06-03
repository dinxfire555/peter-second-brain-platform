import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { HubConfig } from "./config_validator.js";
import { formatError } from "./error_handler.js";
import * as fs from 'fs';
import * as path from 'path';
import { fileURLToPath } from 'url';

// Issue 9: Regex-based manual env interpolation
function expandEnv(value: string): string {
  return value.replace(/\$\{([^}]+)\}/g, (_, name) => process.env[name] ?? '');
}

interface ServerConnection {
  client: Client;
  transport: StdioClientTransport;
  status: 'connecting' | 'connected' | 'offline';
}

interface ToolCacheEntry {
  status: 'connected' | 'offline';
  tools: string[];
  definitions?: any[];
}

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const CACHE_PATH = path.join(__dirname, '..', 'hub_tools_cache.json');

export class HubManager {
  private connections: Map<string, ServerConnection> = new Map();
  private config: HubConfig;
  private toolsCache: Record<string, ToolCacheEntry> = {};

  constructor(config: HubConfig) {
    this.config = config;
  }

  public async connectAll() {
    const promises = Object.entries(this.config.servers).map(([name, serverCfg]) => 
      this.connectToServer(name, serverCfg)
    );
    // Don't await Promise.all here if we want the main server to start even if sub-servers are connecting
    // But for simplicity, we'll await with a broad timeout in the caller if needed.
    // For now, let's just make them parallel.
    await Promise.allSettled(promises);
    // Write-Once: Ghi cache 1 lần duy nhất sau khi TẤT CẢ servers xong
    this.flushCacheToDisk();
  }

  private async connectToServer(name: string, serverCfg: any) {
    console.error(`[Hub] Connecting to server: ${name}`);
    
    // Expand Env Variables & Merge with System Environment
    const env = serverCfg.env ? {
      ...process.env,
      ...Object.fromEntries(
        Object.entries(serverCfg.env).map(([k, v]) => [k, expandEnv(v as string)])
      )
    } : process.env;

    const transport = new StdioClientTransport({
      command: serverCfg.command,
      args: serverCfg.args,
      env: env as any, // Allow undefined if empty
      stderr: "pipe"
    });

    const client = new Client(
      { name: `hub-client-${name}`, version: "1.0.0" },
      { capabilities: {} }
    );

    this.connections.set(name, { client, transport, status: 'connecting' });

    try {
      // Issue 15: Add a 15s timeout for connection
      await Promise.race([
        client.connect(transport),
        new Promise((_, reject) => setTimeout(() => reject(new Error("Connection timeout")), 60000))
      ]);
      this.connections.get(name)!.status = 'connected';
      console.error(`[Hub] Connected to ${name}`);

      // Thu thập tool list và lưu vào RAM cache
      // Timeout 5s — tránh trường hợp listTools() hang và block connectAll()
      try {
        const toolsResult = await Promise.race([
          client.listTools(),
          new Promise<never>((_, reject) =>
            setTimeout(() => reject(new Error("listTools timeout")), 5000)
          )
        ]) as Awaited<ReturnType<typeof client.listTools>>;
        let availableTools = toolsResult.tools.map(t => t.name);
        let availableDefinitions = toolsResult.tools;

        if (serverCfg.disabledTools && Array.isArray(serverCfg.disabledTools)) {
          availableTools = availableTools.filter(t => !serverCfg.disabledTools.includes(t));
          availableDefinitions = availableDefinitions.filter(t => !serverCfg.disabledTools.includes(t.name));
        }
        
        this.toolsCache[name] = {
          status: 'connected',
          tools: availableTools,
          definitions: availableDefinitions
        };
        console.error(`[Hub] Cached ${availableTools.length} tools (out of ${toolsResult.tools.length}) for ${name}`);
      } catch (toolErr) {
        console.error(`[Hub] Could not list tools for ${name}:`, toolErr);
        this.toolsCache[name] = { status: 'connected', tools: [] };  // Connected nhưng tool list bị lỗi
      }

    } catch (error) {
      console.error(`[Hub] Failed to connect to ${name}:`, error);
      this.connections.get(name)!.status = 'offline';
      this.toolsCache[name] = { status: 'offline', tools: [] };
      // Clean up transport if failed
      try { await transport.close(); } catch(e) {}
    }

    // Isolate crash (Issue 8)
    transport.onerror = (err) => {
        console.error(`[Hub] Transport error on ${name}:`, err);
        const conn = this.connections.get(name);
        if (conn) conn.status = 'offline';
    };
    transport.onclose = () => {
        console.warn(`[Hub] Connection closed for ${name}`);
        const conn = this.connections.get(name);
        if (conn) conn.status = 'offline';
    }
  }

  public getClient(name: string): Client | null {
    const conn = this.connections.get(name);
    if (conn && conn.status === 'connected') {
      return conn.client;
    }
    return null;
  }
  
  public getConnectionStatus(name: string): string {
    const conn = this.connections.get(name);
    return conn ? conn.status : 'not_found';
  }

  public getServerNames(): string[] {
    return Object.keys(this.config.servers);
  }

  public flushCacheToDisk(): void {
    const cacheData = {
      hub_pid: process.pid,
      generated_at: new Date().toISOString(),
      servers: this.toolsCache
    };
    try {
      fs.writeFileSync(CACHE_PATH, JSON.stringify(cacheData, null, 2), 'utf8');
      console.error(`[Hub] Tool cache written to ${CACHE_PATH}`);
    } catch (err) {
      // KHÔNG throw — Hub không được crash vì lỗi ghi disk
      console.error(`[Hub] WARNING: Could not write tool cache:`, err);
    }
  }

  public async disconnectAll() {
    console.error(`[Hub] Gracefully disconnecting all sub-MCPs...`);
    for (const [name, conn] of this.connections.entries()) {
      try {
        await conn.transport.close();
      } catch(e) {
        // ignore errors during shutdown
      }
    }
  }

  public disconnectAllSync() {
    // For sync exit handler
    for (const [name, conn] of this.connections.entries()) {
       // Attempt to kill underlying process if available via internal APIs, 
       // StdioClientTransport might not expose child process directly synchronously.
       // However, .close() initiates shutdown.
       conn.transport.close().catch(() => {});
    }
  }
}
