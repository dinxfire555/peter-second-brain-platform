import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { HubManager } from "./hub_manager.js";
import { formatError, formatSuccess } from "./error_handler.js";

export function registerTools(server: McpServer, hubManager: HubManager) {
  
  // Meta-tool 0: hub_list_servers
  server.tool(
    "hub_list_servers",
    "Lấy danh sách tất cả sub-servers đang được quản lý bởi MCP-Hub và trạng thái kết nối của chúng.",
    {},
    async () => {
      // Dùng public method — không truy cập private field trực tiếp
      const serverNames = hubManager.getServerNames();
      const result = serverNames.map(name => ({
        server_name: name,
        status: hubManager.getConnectionStatus(name)
      }));
      return {
        content: [{ type: "text", text: JSON.stringify(formatSuccess(result), null, 2) }]
      };
    }
  );

  // Meta-tool 1: hub_list_tools
  server.tool(
    "hub_list_tools",
    "Lấy danh sách công cụ từ một MCP Server con.",
    {
      server_name: z.string().describe("Tên của server con (VD: atlassian, github)"),
    },
    async ({ server_name }) => {
      const status = hubManager.getConnectionStatus(server_name);
      if (status !== 'connected') {
        return {
          content: [{ type: "text", text: JSON.stringify(formatError(server_name, 503, `Server is ${status}`)) }]
        };
      }

      const client = hubManager.getClient(server_name)!;
      try {
        const toolsResult = await client.listTools();
        return {
          content: [{ type: "text", text: JSON.stringify(formatSuccess(toolsResult.tools), null, 2) }]
        };
      } catch (err: any) {
        return {
          content: [{ type: "text", text: JSON.stringify(formatError(server_name, 500, err.message)) }]
        };
      }
    }
  );

  // Meta-tool 2: hub_execute
  server.tool(
    "hub_execute",
    "Chuyển tiếp lệnh thực thi tới MCP Server con.",
    {
      server_name: z.string().describe("Tên server đích"),
      tool_name: z.string().describe("Tên công cụ muốn gọi"),
      payload: z.any().describe("JSON Object chứa tham số (arguments) cho tool đó"),
    },
    async ({ server_name, tool_name, payload }) => {
      const status = hubManager.getConnectionStatus(server_name);
      if (status !== 'connected') {
        return {
          content: [{ type: "text", text: JSON.stringify(formatError(server_name, 503, `Server is ${status}`)) }]
        };
      }

      const client = hubManager.getClient(server_name)!;
      try {
        let args = payload;
        if (typeof payload === "string") {
          try {
            const trimmed = payload.trim();
            if (trimmed === "" || trimmed === "null") {
              args = null;
            } else if (trimmed === "undefined") {
              args = undefined;
            } else {
              args = JSON.parse(trimmed);
            }
          } catch (e) {
            console.error(`[Hub] Warning: Failed to parse payload string as JSON: ${payload}`);
          }
        }

        // Execute the tool on the sub-mcp
        const result = await client.callTool({
            name: tool_name,
            arguments: args
        });
        return {
          content: [{ type: "text", text: JSON.stringify(formatSuccess(result), null, 2) }]
        };
      } catch (err: any) {
        return {
          content: [{ type: "text", text: JSON.stringify(formatError(server_name, 500, err.message, err)) }]
        };
      }
    }
  );
}
