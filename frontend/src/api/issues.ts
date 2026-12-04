import { getValidated, isMockMode } from "./client"
import { mockAgents, mockIssues } from "./mockData"
import { CreateIssueSchema, IssuesSchema, IssueSchema, type CreateIssue, type Issue } from "@/schemas"
import { request } from "@/lib/requests"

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
      requesterId: 1,
      assignedAgentId: null,
      dateCreated: new Date().toISOString(),
      dateUpdated: null,
      resolvedDate: null,
      requesterName: "Michael Chapisa",
      assignedAgentName: null,
    })
    mockIssues.unshift(created)
    return created
  }
  return request({ method: "POST", url: "/tickets/create", data: parsed }, IssueSchema)
}

export async function updateIssueStatus(
  issueId: number,
  status: Issue["status"],
): Promise<Issue> {
  return request({
    method: "PATCH",
    url: `/agents/tickets/${issueId}/status`,
    data: { status },
  }, IssueSchema)
}

export async function assignIssue(
  issueId: number,
  assignedAgentId: number,
): Promise<Issue> {
  if (isMockMode) {
    const issue = mockIssues.find((item) => item.id === issueId)
    const agent = mockAgents.find((item) => item.id === assignedAgentId && item.isActive)
    if (!issue || !agent) throw new Error("Unable to assign this issue.")
    Object.assign(issue, {
      assignedAgentId: agent.id,
      assignedAgentName: `${agent.firstName} ${agent.lastName}`,
    })
    return IssueSchema.parse(issue)
  }
  return request({
    method: "PATCH",
    url: `/agents/tickets/${issueId}/assign`,
    data: { assignedAgentId },
  }, IssueSchema)
}

export async function claimIssue(
  issueId: number,
  agentId: number,
): Promise<Issue> {
  if (isMockMode) {
    const issue = mockIssues.find((item) => item.id === issueId)
    const agent = mockAgents.find((item) => item.id === agentId && item.isActive)
    if (!issue || !agent || issue.assignedAgentId !== null) {
      throw new Error("Unable to claim this issue.")
    }
    Object.assign(issue, {
      assignedAgentId: agent.id,
      assignedAgentName: `${agent.firstName} ${agent.lastName}`,
    })
    return IssueSchema.parse(issue)
  }
  return request({
    method: "POST",
    url: `/agents/tickets/${issueId}/claim`,
  }, IssueSchema)
}
