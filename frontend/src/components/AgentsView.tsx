import { useMemo, useState } from "react"
import { createColumnHelper } from "@tanstack/react-table"
import { Link } from "@tanstack/react-router"
import { Plus, Search } from "lucide-react"
import { useAgentsQuery, useIssuesQuery, useSessionQuery } from "@/hooks"
import type { Agent } from "@/schemas"
import { DataTable, resolveITTableFeatures } from "./DataTable"
import { PageTitle, QueryError, QueryLoading } from "./Primitives"

const column = createColumnHelper<typeof resolveITTableFeatures, Agent>()

export function AgentsView() {
  const query = useAgentsQuery()
  const issuesQuery = useIssuesQuery()
  const sessionQuery = useSessionQuery()
  const [search, setSearch] = useState("")
  const [activeFilter, setActiveFilter] = useState("ALL")
  const rows = useMemo(() => (query.data ?? []).filter((agent) => {
    const queryText = `${agent.first_name} ${agent.last_name} ${agent.email}`.toLowerCase()
    return queryText.includes(search.toLowerCase())
      && (activeFilter === "ALL" || agent.is_active === (activeFilter === "ACTIVE"))
  }), [activeFilter, query.data, search])

  const activeCount = (query.data ?? []).filter((agent) => agent.is_active).length
  const isSeniorAgent = sessionQuery.data?.actor_type === "agent"
    && sessionQuery.data.agent.role === "SENIOR_AGENT"
  const assignedByAgent = useMemo(() => {
    const counts = new Map<number, number>()
    for (const issue of issuesQuery.data ?? []) {
      if (issue.assigned_agent_id !== null) {
        counts.set(issue.assigned_agent_id, (counts.get(issue.assigned_agent_id) ?? 0) + 1)
      }
    }
    return counts
  }, [issuesQuery.data])
  const agentColumns = useMemo(() => column.columns([
    column.accessor((agent) => `${agent.first_name} ${agent.last_name}`, {
      id: "agent",
      header: "Agent",
      cell: ({ row, getValue }) => (
        <div className="flex min-w-[175px] items-center gap-3">
          <span className="grid size-9 shrink-0 place-items-center rounded-full bg-[#b9d1d6] text-xs font-semibold text-primary">
            {getValue().split(" ").map((part) => part[0]).join("")}
          </span>
          <div>
            <p className="font-semibold">{getValue()}</p>
            <p className="mt-0.5 text-[10px] text-muted-foreground">{row.original.role === "SENIOR_AGENT" ? "Senior agent" : "Support agent"}</p>
          </div>
        </div>
      ),
    }),
    column.accessor("email", { header: "Email" }),
    column.accessor((agent) => agent.department_id ? `Department #${agent.department_id}` : "No department", {
      id: "department", header: "Department",
    }),
    column.accessor((agent) => assignedByAgent.get(agent.id) ?? 0, {
      id: "assigned", header: "Assigned issues",
    }),
    column.accessor("is_active", {
      header: "Status",
      cell: ({ getValue }) => (
        <span className={`inline-flex min-w-[78px] justify-center rounded-full px-3 py-1 text-[11px] font-semibold ${getValue() ? "bg-[#d9f0f3]" : "bg-[#d3e6e9]"}`}>
          {getValue() ? "Active" : "Inactive"}
        </span>
      ),
    }),
  ]), [assignedByAgent])

  if (query.isPending) return <QueryLoading label="Loading agents..." />
  if (query.error) return <QueryError message="Unable to load agents. Check your API configuration and try again." />

  return (
    <>
      <PageTitle
        title="Agents"
        description="Manage your support team and assigned issues"
        action={isSeniorAgent ? (
          <Link to="/agents/new" className="inline-flex h-9 items-center gap-2 rounded-md bg-primary px-4 text-xs font-medium text-primary-foreground hover:bg-primary/90">
            <Plus size={15} /> Create Agent
          </Link>
        ) : (
          <button
            type="button"
            disabled
            title="Only senior agents can create agents."
            className="inline-flex h-9 cursor-not-allowed items-center gap-2 rounded-md bg-primary px-4 text-xs font-medium text-primary-foreground opacity-50"
          >
            <Plus size={15} /> Create Agent
          </button>
        )}
      />
      <div className="mb-5 flex items-center gap-3">
        <label className="flex h-9 flex-1 items-center gap-2 rounded-md border border-border bg-card px-3 text-muted-foreground focus-within:ring-2 focus-within:ring-ring/40">
          <Search size={15} />
          <input
            className="w-full bg-transparent text-xs outline-none placeholder:text-muted-foreground"
            placeholder="Search agents by name or email"
            aria-label="Search agents"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <select
          className="h-9 min-w-[132px] rounded-md border border-border bg-card px-3 text-xs"
          aria-label="Filter agents by status"
          value={activeFilter}
          onChange={(event) => setActiveFilter(event.target.value)}
        >
          <option value="ALL">All statuses</option>
          <option value="ACTIVE">Active</option>
          <option value="INACTIVE">Inactive</option>
        </select>
        <span className="ml-auto whitespace-nowrap text-xs text-muted-foreground max-sm:hidden">
          {query.data?.length ?? 0} agents · {activeCount} active
        </span>
      </div>
      <DataTable key={`${search}:${activeFilter}`} columns={agentColumns} data={rows} emptyText="No agents match this search." />
    </>
  )
}
