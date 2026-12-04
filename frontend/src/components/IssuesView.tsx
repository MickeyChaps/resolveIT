import { useMemo, useState } from "react"
import { createColumnHelper } from "@tanstack/react-table"
import { Link } from "@tanstack/react-router"
import { Plus, Search } from "lucide-react"
import {
  useAssignIssueMutation,
  useClaimIssueMutation,
  useIssuesQuery,
  useSessionQuery,
  useUpdateIssueStatusMutation,
  useAgentsQuery,
} from "@/hooks"
import type { Agent, Issue } from "@/schemas"
import { DataTable, resolveITTableFeatures } from "./DataTable"
import { MetricCard, PageTitle, PriorityBadge, QueryError, QueryLoading, StatusBadge, formatDate } from "./Primitives"

const column = createColumnHelper<typeof resolveITTableFeatures, Issue>()
const categoryLabel: Record<Issue["category"], string> = {
  NETWORK: "Network",
  HARDWARE: "Laptops",
  CYBER: "Cyber",
}
const issueStatuses: Issue["status"][] = [
  "OPEN",
  "UNASSIGNED",
  "IN_PROGRESS",
  "TESTING",
  "RESOLVED",
  "REOPENED",
]

const columns = column.columns([
  column.accessor("title", {
    header: "Title",
    cell: ({ row }) => (
      <div className="min-w-[115px]">
        <p className="font-semibold">{row.original.title}</p>
        <p className="mt-1 text-[10px] text-muted-foreground">#IT-{row.original.id}</p>
      </div>
    ),
  }),
  column.accessor((issue) => issue.description ?? "", {
    id: "description",
    header: "Description",
    cell: ({ getValue }) => <span className="block max-w-[150px] truncate text-muted-foreground">{getValue()}</span>,
  }),
  column.accessor("category", { header: "Category", cell: ({ getValue }) => categoryLabel[getValue()] }),
  column.accessor("priority", { header: "Priority", cell: ({ getValue }) => <PriorityBadge priority={getValue()} /> }),
  column.accessor("status", {
    header: "Status",
    cell: ({ row }) => <IssueStatusCell issue={row.original} />,
  }),
  column.accessor((issue) => issue.requesterName ?? `User ${issue.requesterId}`, {
    id: "requester", header: "Requester",
  }),
  column.accessor((issue) => issue.assignedAgentName ?? "—", {
    id: "agent",
    header: "Assigned Agent",
    cell: ({ row }) => <IssueAssignmentCell issue={row.original} />,
  }),
  column.accessor("dateCreated", {
    header: "Created At",
    cell: ({ getValue }) => <span className="whitespace-nowrap">{formatDate(getValue())}</span>,
  }),
  column.accessor((issue) => issue.resolvedDate ?? "—", {
    id: "resolved", header: "Resolved At",
    cell: ({ getValue }) => getValue() === "—" ? "—" : formatDate(getValue()),
  }),
])

export function IssuesView({ mine = false }: { mine?: boolean }) {
  const query = useIssuesQuery(true, mine ? 10_000 : false)
  const sessionQuery = useSessionQuery()
  const [search, setSearch] = useState("")
  const [status, setStatus] = useState("ALL")
  const [priority, setPriority] = useState("ALL")
  const [category, setCategory] = useState("ALL")

  const rows = useMemo(() => (query.data ?? []).filter((issue) => {
    const matchesText = `${issue.title} ${issue.description ?? ""} ${issue.requesterName ?? ""}`
      .toLowerCase().includes(search.toLowerCase())
    return matchesText
      && (status === "ALL" || issue.status === status)
      && (priority === "ALL" || issue.priority === priority)
      && (category === "ALL" || issue.category === category)
  }), [category, priority, query.data, search, status])

  if (query.isPending) return <QueryLoading label="Loading issues..." />
  if (query.error) return <QueryError message="Unable to load issues. Check your API configuration and try again." />
  const list = query.data ?? []
  const metrics = [
    [mine ? "My Issues" : "Total Issues", list.length],
    ["Resolved", list.filter((issue) => issue.status === "RESOLVED").length],
    ["Unassigned", list.filter((issue) => issue.assignedAgentId === null).length],
    ["Open", list.filter((issue) => issue.status === "OPEN" || issue.status === "REOPENED").length],
  ]
  const isAgent = sessionQuery.data?.actorType === "agent"

  return (
    <>
      <PageTitle
        title={mine ? "Issues" : "Issues"}
        description={mine ? "Your personal requests" : "Manage and track IT requests"}
        action={mine ? (
          <Link to="/my-issues/new" className="inline-flex h-9 items-center gap-2 rounded-md bg-primary px-4 text-xs font-medium text-primary-foreground hover:bg-primary/90">
            <Plus size={15} /> Create Issue
          </Link>
        ) : undefined}
      />
      <section className="mb-5 grid grid-cols-4 gap-5 max-xl:grid-cols-2 max-sm:grid-cols-1">
        {metrics.map(([label, value]) => <MetricCard key={String(label)} label={String(label)} value={value} />)}
      </section>
      <div className="mb-3 flex flex-wrap items-center gap-3">
        <label className="flex h-9 min-w-[190px] flex-1 items-center gap-2 rounded-md border border-border bg-card px-3 text-muted-foreground focus-within:ring-2 focus-within:ring-ring/40">
          <Search size={15} />
          <input
            className="min-w-0 flex-1 bg-transparent text-xs outline-none placeholder:text-muted-foreground"
            placeholder="Search issues"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            aria-label="Search issues"
          />
        </label>
        <FilterSelect ariaLabel="Filter by status" value={status} onChange={setStatus} options={[
          ["ALL", "All statuses"], ["OPEN", "Open"], ["IN_PROGRESS", "In Progress"],
          ["UNASSIGNED", "Unassigned"], ["RESOLVED", "Resolved"], ["TESTING", "Testing"],
        ]} />
        <FilterSelect ariaLabel="Filter by priority" value={priority} onChange={setPriority} options={[
          ["ALL", "All priorities"], ["HIGH", "High"], ["MEDIUM", "Medium"], ["LOW", "Low"],
        ]} />
        <FilterSelect ariaLabel="Filter by category" value={category} onChange={setCategory} options={[
          ["ALL", "All categories"], ["NETWORK", "Network"], ["HARDWARE", "Laptops"], ["CYBER", "Cyber"],
        ]} />
        {!mine && isAgent && (
          <Link to="/issues/new" className="inline-flex h-9 items-center gap-2 rounded-md bg-primary px-4 text-xs font-medium text-primary-foreground hover:bg-primary/90">
            <Plus size={15} /> Create Issue
          </Link>
        )}
      </div>
      <DataTable
        key={`${search}:${status}:${priority}:${category}`}
        columns={columns}
        data={rows}
        emptyText="No issues match these filters."
      />
    </>
  )
}

function IssueStatusCell({ issue }: { issue: Issue }) {
  const sessionQuery = useSessionQuery()
  const mutation = useUpdateIssueStatusMutation()
  const isAgent = sessionQuery.data?.actorType === "agent"

  if (!isAgent) return <StatusBadge status={issue.status} />

  return (
    <div className="min-w-[130px]">
      <select
        aria-label={`Update status for issue ${issue.id}`}
        className="h-8 w-full rounded-md border border-border bg-card px-2 text-xs outline-none focus:ring-2 focus:ring-ring/40"
        disabled={mutation.isPending}
        value={issue.status}
        onChange={(event) => {
          const nextStatus = issueStatuses.find((status) => status === event.target.value)
          if (nextStatus) mutation.mutate({ issueId: issue.id, status: nextStatus })
        }}
      >
        {issueStatuses.map((status) => (
          <option value={status} key={status}>{status.replaceAll("_", " ")}</option>
        ))}
      </select>
      {mutation.error && <p className="mt-1 text-[10px] text-destructive" role="alert">Status update failed.</p>}
    </div>
  )
}

function IssueAssignmentCell({ issue }: { issue: Issue }) {
  const sessionQuery = useSessionQuery()
  const session = sessionQuery.data
  const currentAgent = session?.actorType === "agent" ? session.agent : undefined
  const isSeniorAgent = currentAgent?.role === "SENIOR_AGENT"
  const agentsQuery = useAgentsQuery(Boolean(currentAgent))
  const assignMutation = useAssignIssueMutation()
  const claimMutation = useClaimIssueMutation()
  const mutationPending = assignMutation.isPending || claimMutation.isPending
  const assignedAgent = agentsQuery.data?.find((agent) => agent.id === issue.assignedAgentId)
  const assignedAgentName = issue.assignedAgentName
    ?? (assignedAgent ? `${assignedAgent.firstName} ${assignedAgent.lastName}` : "—")

  if (!currentAgent) return <span>{assignedAgentName}</span>

  if (isSeniorAgent) {
    const availableAgents = (agentsQuery.data ?? []).filter(
      (agent) => agent.isActive || agent.id === issue.assignedAgentId,
    )
    return (
      <div className="min-w-[150px]">
        <select
          aria-label={`Assign issue ${issue.id}`}
          className="h-8 w-full rounded-md border border-border bg-card px-2 text-xs outline-none focus:ring-2 focus:ring-ring/40 disabled:opacity-60"
          disabled={mutationPending || agentsQuery.isPending || Boolean(agentsQuery.error)}
          value={issue.assignedAgentId?.toString() ?? ""}
          onChange={(event) => {
            const assignedAgentId = Number(event.target.value)
            if (Number.isInteger(assignedAgentId) && assignedAgentId > 0) {
              assignMutation.mutate({ issueId: issue.id, assignedAgentId })
            }
          }}
        >
          <option value="" disabled>
            {agentsQuery.isPending ? "Loading agents..." : "Unassigned"}
          </option>
          {availableAgents.map((agent: Agent) => (
            <option value={agent.id} key={agent.id}>
              {agent.firstName} {agent.lastName}
              {!agent.isActive ? " (inactive)" : ""}
            </option>
          ))}
        </select>
        {agentsQuery.error && (
          <p className="mt-1 text-[10px] text-destructive" role="alert">Could not load agents.</p>
        )}
        {assignMutation.error && (
          <p className="mt-1 text-[10px] text-destructive" role="alert">
            Assignment failed: {assignMutation.error.message}
          </p>
        )}
      </div>
    )
  }

  if (issue.assignedAgentId !== null && issue.assignedAgentId !== currentAgent.id) {
    return <span>{assignedAgentName}</span>
  }

  const claimedByCurrentAgent = issue.assignedAgentId === currentAgent.id
  return (
    <div className="min-w-[150px]">
      <select
        aria-label={`Claim issue ${issue.id}`}
        className="h-8 w-full rounded-md border border-border bg-card px-2 text-xs outline-none focus:ring-2 focus:ring-ring/40 disabled:opacity-60"
        disabled={mutationPending || claimedByCurrentAgent}
        value={claimedByCurrentAgent ? "self" : ""}
        onChange={(event) => {
          if (event.target.value === "self") {
            claimMutation.mutate({ issueId: issue.id, agentId: currentAgent.id })
          }
        }}
      >
        {claimedByCurrentAgent ? (
          <option value="self">Assigned to you</option>
        ) : (
          <>
            <option value="" disabled>Unassigned</option>
            <option value="self">Take this ticket</option>
          </>
        )}
      </select>
      {claimMutation.error && (
        <p className="mt-1 text-[10px] text-destructive" role="alert">Could not claim ticket.</p>
      )}
    </div>
  )
}

function FilterSelect({
  ariaLabel,
  value,
  onChange,
  options,
}: {
  ariaLabel: string
  value: string
  onChange: (value: string) => void
  options: Array<[string, string]>
}) {
  return (
    <select
      className="h-9 min-w-[128px] rounded-md border border-border bg-card px-3 text-xs outline-none focus:ring-2 focus:ring-ring/40"
      aria-label={ariaLabel}
      value={value}
      onChange={(event) => onChange(event.target.value)}
    >
      {options.map(([option, label]) => <option key={option} value={option}>{label}</option>)}
    </select>
  )
}
