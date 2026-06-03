export interface ServerConfig {
  command: string;
  args?: string[];
  env?: Record<string, string>;
  disabledTools?: string[];
}

export interface HubConfig {
  servers: Record<string, ServerConfig>;
}

export function validateConfig(config: any): HubConfig {
  if (!config || typeof config !== 'object') {
    throw new Error("Invalid hub_config.json: Root must be an object.");
  }
  
  if (!config.servers || typeof config.servers !== 'object') {
    throw new Error("Invalid hub_config.json: Missing 'servers' object.");
  }

  for (const [name, cfg] of Object.entries(config.servers)) {
    const serverCfg = cfg as any;
    if (!serverCfg.command) {
      throw new Error(`Invalid configuration for server "${name}": Missing "command".`);
    }
    if (serverCfg.args && !Array.isArray(serverCfg.args)) {
      throw new Error(`Invalid configuration for server "${name}": "args" must be an array.`);
    }
    if (serverCfg.env && typeof serverCfg.env !== 'object') {
      throw new Error(`Invalid configuration for server "${name}": "env" must be an object.`);
    }
    if (serverCfg.disabledTools && !Array.isArray(serverCfg.disabledTools)) {
      throw new Error(`Invalid configuration for server "${name}": "disabledTools" must be an array.`);
    }
  }

  return config as HubConfig;
}
