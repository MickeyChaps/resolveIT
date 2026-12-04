import { getValidated, isMockMode } from "./client"
import { mockAgents } from "./mockData"
import { AgentSchema, AgentsSchema, CreateAgentSchema, type CreateAgent } from "@/schemas"
import { request } from "@/lib/requests"

export function getAgents() {
  return getValidated("/agents", AgentsSchema, mockAgents)
}

export async function createAgent(input: CreateAgent) {
  const parsed = CreateAgentSchema.parse(input)
  if (isMockMode) {
    const [firstName, ...rest] = parsed.firstName.trim().split(/\s+/)
    const created = AgentSchema.parse({
      id: Date.now(),
      firstName,
      lastName: [rest.join(" "), parsed.lastName].filter(Boolean).join(" "),
      email: parsed.email,
      departmentId: null,
      role: "JUNIOR_AGENT",
      isActive: parsed.isActive,
      dateCreated: new Date().toISOString(),
      dateUpdated: null,
      assignedIssues: 0,
    })
    mockAgents.unshift(created)
    return created
  }
  const created = await request({
    method: "POST",
    url: "/agents",
    data: {
      firstName: parsed.firstName,
      lastName: parsed.lastName,
      email: parsed.email,
      password: parsed.password,
      departmentId: null,
      role: "JUNIOR_AGENT",
    },
  }, AgentSchema)
  if (!parsed.isActive) {
    return request({
      method: "PATCH",
      url: `/agents/${created.id}/active`,
      params: { isActive: false },
    }, AgentSchema)
  }
  return created
}
