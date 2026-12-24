import { searchItems } from "../lib/guide"
export const GET = () =>
  new Response(JSON.stringify(searchItems), { headers: { "Content-Type": "application/json" } })
