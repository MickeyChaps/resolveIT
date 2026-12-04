import { apiClient, getValidated, isMockMode } from "./client"
import { mockIssues } from "./mockData"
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
