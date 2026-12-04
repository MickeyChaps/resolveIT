import { apiClient, getValidated, isMockMode } from "./client"
import { mockAgents } from "./mockData"
import { AgentSchema, AgentsSchema, CreateAgentSchema, type CreateAgent } from "@/schemas"

export function getAgents() {
  return getValidated("/agents", AgentsSchema, mockAgents)
}

export async function createAgent(input: CreateAgent) {
  const parsed = CreateAgentSchema.parse(input)
  if (isMockMode) {
    const [first_name, ...rest] = parsed.first_name.trim().split(/\s+/)
    const created = AgentSchema.parse({
      id: Date.now(),
      first_name,
      last_name: [rest.join(" "), parsed.last_name].filter(Boolean).join(" "),
      email: parsed.email,
      department_id: null,
      role: "JUNIOR_AGENT",
      is_active: parsed.is_active,
      date_created: new Date().toISOString(),
      date_updated: null,
      assigned_issues: 0,
    })
    mockAgents.unshift(created)
    return created
  }
  const response = await apiClient.post<unknown>("/agents", {
    first_name: parsed.first_name,
    last_name: parsed.last_name,
    email: parsed.email,
    password: parsed.password,
    department_id: null,
    role: "JUNIOR_AGENT",
  })
  const created = AgentSchema.parse(response.data)
  if (!parsed.is_active) {
    const updated = await apiClient.patch<unknown>(`/agents/${created.id}/active`, null, {
      params: { is_active: false },
    })
    return AgentSchema.parse(updated.data)
  }
  return created
}
