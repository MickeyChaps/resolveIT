import { apiClient, getValidated, isMockMode } from "./client"
import { mockAgents, mockIssues } from "./mockData"
import { CreateIssueSchema, IssuesSchema, IssueSchema, type CreateIssue, type Issue } from "@/schemas"

export function getIssues() {
  return getValidated("/tickets/all-tickets", IssuesSchema, mockIssues)
}

export async function createIssue(input: CreateIssue) {
  const parsed = CreateIssueSchema.parse(input)
  if (isMockMode) {
    const created = IssueSchema.parse({
      ...parsed,
      id: Date.now(),
      description: parsed.description,
      status: "UNASSIGNED",
      requester_id: 1,
      assigned_agent_id: null,
      date_created: new Date().toISOString(),
      date_updated: null,
      resolved_date: null,
      requester_name: "Michael Chapisa",
      assigned_agent_name: null,
    })
    mockIssues.unshift(created)
    return created
  }
  const response = await apiClient.post<unknown>("/tickets/create", parsed)
  return IssueSchema.parse(response.data)
}

export async function updateIssueStatus(
  issueId: number,
  status: Issue["status"],
): Promise<Issue> {
  const response = await apiClient.patch<unknown>(
    `/agents/tickets/${issueId}/status`,
    { status },
  )
  return IssueSchema.parse(response.data)
}

export async function assignIssue(
  issueId: number,
  assignedAgentId: number,
): Promise<Issue> {
  if (isMockMode) {
    const issue = mockIssues.find((item) => item.id === issueId)
    const agent = mockAgents.find((item) => item.id === assignedAgentId && item.is_active)
    if (!issue || !agent) throw new Error("Unable to assign this issue.")
    Object.assign(issue, {
      assigned_agent_id: agent.id,
      assigned_agent_name: `${agent.first_name} ${agent.last_name}`,
    })
    return IssueSchema.parse(issue)
  }
  const response = await apiClient.patch<unknown>(
    `/agents/tickets/${issueId}/assign`,
    { assigned_agent_id: assignedAgentId },
  )
  return IssueSchema.parse(response.data)
}

export async function claimIssue(
  issueId: number,
  agentId: number,
): Promise<Issue> {
  if (isMockMode) {
    const issue = mockIssues.find((item) => item.id === issueId)
    const agent = mockAgents.find((item) => item.id === agentId && item.is_active)
    if (!issue || !agent || issue.assigned_agent_id !== null) {
      throw new Error("Unable to claim this issue.")
    }
    Object.assign(issue, {
      assigned_agent_id: agent.id,
      assigned_agent_name: `${agent.first_name} ${agent.last_name}`,
    })
    return IssueSchema.parse(issue)
  }
  const response = await apiClient.post<unknown>(
    `/agents/tickets/${issueId}/claim`,
  )
  return IssueSchema.parse(response.data)
}
