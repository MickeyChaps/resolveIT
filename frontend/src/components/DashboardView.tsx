import { useMemo } from "react"
import { useDashboardQuery, useIssuesQuery } from "@/hooks"
import type { Dashboard, Issue } from "@/schemas"
import { MetricCard, PageTitle, QueryError, QueryLoading } from "./Primitives"

const breakdownColors = ["#193438", "#65aab7", "#81a0b5"]
const categoryLabels: Record<Issue["category"], string> = {
  NETWORK: "Network",
  HARDWARE: "Laptops",
  CYBER: "Cyber",
}

function ActivityChart({ data }: { data: Dashboard["activity"] }) {
  const max = Math.max(1, ...data.map((point) => Math.max(point.created, point.resolved)))
  return (
    <div className="mt-4 flex-1">
      <div className="grid h-full min-h-[145px] grid-cols-[24px_1fr] gap-2">
        <div className="flex flex-col justify-between pb-3 text-[10px] text-muted-foreground">
          {[max, Math.ceil(max / 2), 0].map((value, index) => <span key={`${value}-${index}`}>{value}</span>)}
        </div>
        <div className="relative flex items-end justify-around border-b border-border/70 pb-0">
          <div className="absolute inset-x-0 top-[1px] border-t border-border/60" />
          <div className="absolute inset-x-0 top-1/2 border-t border-border/60" />
          {data.map((point) => (
            <div className="z-[1] flex h-full w-[12%] flex-col items-center justify-end gap-2" key={point.month}>
              <div className="flex h-[calc(100%-24px)] items-end gap-1">
                <span
                  className="w-7 rounded-t-md bg-primary"
                  style={{ height: `${Math.max(point.created ? 5 : 1, (point.created / max) * 100)}%` }}
                />
                <span
                  className="w-7 rounded-t-md bg-[#81a0b5]"
                  style={{ height: `${Math.max(point.resolved ? 5 : 1, (point.resolved / max) * 100)}%` }}
                />
              </div>
              <span className="text-[10px] text-muted-foreground">{point.month}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function BreakdownCard({
  title,
  total,
  items,
}: {
  title: string
  total: number
  items: Array<{ label: string; count: number }>
}) {
  const slices = items.map((item, index) => {
    const start = items.slice(0, index).reduce((sum, previous) => sum + previous.count, 0)
    const end = start + item.count
    const startPercent = total ? (start / total) * 100 : 0
    const endPercent = total ? (end / total) * 100 : 0
    return `${breakdownColors[index % breakdownColors.length]} ${startPercent}% ${endPercent}%`
  })
  return (
    <article className="h-full rounded-lg bg-card p-5 shadow-sm">
      <h3 className="text-sm font-bold">{title}</h3>
      <div className="mt-4 flex h-[calc(100%-36px)] items-center justify-center gap-6">
        <div
          className="donut-chart relative grid size-[110px] shrink-0 place-items-center rounded-full"
          style={{
            background: total ? `conic-gradient(${slices.join(", ")})` : "conic-gradient(var(--muted) 0 100%)",
          }}
          aria-label={`${total} total`}
        >
          <div className="grid size-[64px] place-items-center rounded-full bg-card text-xl font-bold">{total}</div>
        </div>
        <ul className="min-w-0 flex-1 space-y-3">
          {items.map((item, index) => (
            <li className="flex items-center gap-2 text-xs" key={item.label}>
              <span className="size-2 shrink-0 rounded-full" style={{ backgroundColor: breakdownColors[index % breakdownColors.length] }} />
              <span className="min-w-0 flex-1 truncate text-muted-foreground">{item.label}</span>
              <span className="font-semibold">{item.count}</span>
            </li>
          ))}
        </ul>
      </div>
    </article>
  )
}

export function DashboardView({ mine = false }: { mine?: boolean }) {
  const dashboardQuery = useDashboardQuery(!mine)
  const issuesQuery = useIssuesQuery(mine)
  const personalDashboard = useMemo(
    () => issuesQuery.data ? createPersonalDashboard(issuesQuery.data) : null,
    [issuesQuery.data],
  )

  if (mine ? issuesQuery.isPending : dashboardQuery.isPending) {
    return <QueryLoading label="Loading dashboard..." />
  }
  if (mine ? issuesQuery.error : dashboardQuery.error) {
    return <QueryError message="Unable to load dashboard data. Check your API configuration and try again." />
  }
  const dashboard = mine ? personalDashboard : dashboardQuery.data
  if (!dashboard) return <QueryLoading label="Loading dashboard..." />

  const stats = mine
    ? [
        ["My Issues", dashboard.summary.total_issues],
        ["Resolved", dashboard.summary.resolved],
        ["Open", issuesQuery.data?.filter((issue) => issue.status === "OPEN" || issue.status === "REOPENED").length ?? 0],
        ["In Progress", issuesQuery.data?.filter((issue) => issue.status === "IN_PROGRESS").length ?? 0],
      ]
    : [
        ["Total Issues", dashboard.summary.total_issues],
        ["Resolved", dashboard.summary.resolved],
        ["Unassigned", dashboard.summary.unassigned],
        ["Open", dashboard.summary.open],
      ]
  const secondData = mine
    ? createPersonalStatusBreakdown(issuesQuery.data ?? [])
    : dashboard.by_agent.items
  const secondTotal = mine ? dashboard.summary.total_issues : dashboard.by_agent.total

  return (
    <div className="grid min-h-[calc(100vh-152px)] grid-rows-[auto_minmax(220px,1fr)_minmax(230px,1fr)] gap-5 max-xl:grid-rows-[auto_220px_minmax(230px,1fr)] max-md:min-h-0 max-md:grid-rows-none">
      <div className={mine ? "space-y-5" : ""}>
        {mine && <PageTitle title="My Dashboard" />}
        <section className="grid grid-cols-4 gap-5 max-xl:grid-cols-2 max-sm:grid-cols-1">
          {stats.map(([label, value]) => <MetricCard key={String(label)} label={String(label)} value={value} />)}
        </section>
      </div>
      <section className="flex min-h-0 flex-col rounded-lg bg-card p-5 shadow-sm">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-sm font-bold">{mine ? "My issue activity" : "Issue activity"}</h2>
            {mine && <p className="mt-1 text-[11px] text-muted-foreground">Last 6 months</p>}
          </div>
          <div className="flex gap-4 text-[10px] text-muted-foreground">
            <span className="flex items-center gap-1.5"><i className="size-2 rounded-full bg-primary" />Created</span>
            <span className="flex items-center gap-1.5"><i className="size-2 rounded-full bg-[#81a0b5]" />Resolved</span>
          </div>
        </div>
        <ActivityChart data={dashboard.activity} />
      </section>
      <section className="grid min-h-0 grid-cols-2 gap-5 max-md:grid-cols-1">
        <BreakdownCard title={mine ? "My issues by category" : "Issues by category"} total={dashboard.by_category.total} items={dashboard.by_category.items} />
        <BreakdownCard
          title={mine ? "My issues by status" : "Issues by Agent"}
          total={secondTotal}
          items={secondData}
        />
      </section>
    </div>
  )
}

function createPersonalDashboard(issues: Issue[]): Dashboard {
  const now = new Date()
  const activity = Array.from({ length: 6 }, (_, index) => {
    const monthStart = new Date(now.getFullYear(), now.getMonth() - 5 + index, 1)
    const nextMonth = new Date(now.getFullYear(), now.getMonth() - 4 + index, 1)
    return {
      month: monthStart.toLocaleString("en", { month: "short" }),
      created: issues.filter((issue) => {
        const created = new Date(issue.date_created)
        return created >= monthStart && created < nextMonth
      }).length,
      resolved: issues.filter((issue) => {
        if (!issue.resolved_date) return false
        const resolved = new Date(issue.resolved_date)
        return resolved >= monthStart && resolved < nextMonth
      }).length,
    }
  })
  const byCategory = Object.entries(categoryLabels).map(([category, label]) => ({
    label,
    count: issues.filter((issue) => issue.category === category).length,
  }))
  const resolved = issues.filter((issue) => issue.status === "RESOLVED").length
  const open = issues.filter((issue) => issue.status === "OPEN" || issue.status === "REOPENED").length
  return {
    range: "6m",
    summary: {
      total_issues: issues.length,
      resolved,
      unassigned: issues.filter((issue) => issue.assigned_agent_id === null).length,
      open,
    },
    activity,
    by_category: {
      total: byCategory.reduce((sum, item) => sum + item.count, 0),
      items: byCategory,
    },
    by_agent: { total: 0, items: [] },
  }
}

function createPersonalStatusBreakdown(issues: Issue[]) {
  const statuses = ["OPEN", "IN_PROGRESS", "TESTING", "RESOLVED", "UNASSIGNED", "REOPENED"] as const
  return statuses
    .map((status) => ({
      label: status.replaceAll("_", " "),
      count: issues.filter((issue) => issue.status === status).length,
    }))
    .filter((item) => item.count > 0)
}
