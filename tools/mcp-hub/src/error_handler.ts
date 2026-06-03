export function formatError(source: string, code: number, message: string, details?: any): any {
  return {
    status: "error",
    source,
    code,
    message,
    details
  };
}

export function formatSuccess(data: any): any {
  return {
    status: "ok",
    data
  };
}
