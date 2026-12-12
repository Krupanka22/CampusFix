import { QueryClient } from "@tanstack/react-query";
export const client = new QueryClient();
export async function refreshSession() {
  await client.cancelQueries();
  client.removeQueries({ predicate: (q) => q.queryKey[0] !== "health/" });
  await client.invalidateQueries({ queryKey: ["health/"] });
}
