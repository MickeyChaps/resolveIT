import type { ReactNode } from "react"
import { AlertCircle, LoaderCircle } from "lucide-react"
import type { Issue } from "@/schemas"

export function PageTitle({
  title,
  description,
  action,
}: {
  title: string
  description?: string
  action?: ReactNode
}) {
  return (
    <div className="mb-6 flex items-start justify-between gap-4">
      <div>
        <h1 className="text-[26px] font-bold leading-tight tracking-[-0.03em]">{title}</h1>
        {description && <p className="mt-1 text-sm text-muted-foreground">{description}</p>}
      </div>
      {action}
    </div>
  )
}

export function MetricCard({ label, value }: { label: string; value: string | number }) {
  return (
    <article className="rounded-lg bg-card px-6 py-5 shadow-sm">
      <p className="text-[17px] text-muted-foreground">{label}</p>
      <p className="mt-1 text-[32px] font-bold leading-none tracking-tight">{value}</p>
    </article>
  )
}

const statusNames: Record<Issue["status"], string> = {
  OPEN: "Open",
  UNASSIGNED: "Unassigned",
  IN_PROGRESS: "In Progress",
  TESTING: "Testing",
  RESOLVED: "Resolved",
  REOPENED: "Reopened",
}

export function StatusBadge({ status }: { status: Issue["status"] }) {
  const color =
    status === "RESOLVED" ? "bg-[#bfdcc9]" :
      status === "IN_PROGRESS" || status === "TESTING" ? "bg-[#c6dce1]" :
        status === "UNASSIGNED" ? "bg-[#d7e3e5]" :
          status === "REOPENED" ? "bg-[#f2d6a8]" : "bg-[#edc3c6]"
  return (
    <span className={`inline-flex min-w-[74px] justify-center rounded-full px-2.5 py-1 text-[11px] font-semibold ${color}`}>
      {statusNames[status]}
    </span>
  )
}

export function PriorityBadge({ priority }: { priority: Issue["priority"] }) {
  const color = priority === "HIGH" ? "bg-[#edc3c6]" : priority === "MEDIUM" ? "bg-[#d4e2e4]" : "bg-[#cddde1]"
  const label = priority.charAt(0) + priority.slice(1).toLowerCase()
  return <span className={`inline-flex min-w-[64px] justify-center rounded-full px-2.5 py-1 text-[11px] font-semibold ${color}`}>{label}</span>
}

export function QueryLoading({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="flex min-h-40 items-center justify-center gap-2 text-sm text-muted-foreground">
      <LoaderCircle className="animate-spin" size={18} />
      {label}
    </div>
  )
}

export function QueryError({ message }: { message: string }) {
  return (
    <div role="alert" className="flex items-center gap-3 rounded-lg border border-destructive/30 bg-card p-5 text-sm text-destructive">
      <AlertCircle size={20} />
      <span>{message}</span>
    </div>
  )
}

export function FieldError({ children }: { children?: ReactNode }) {
  if (!children) return null
  return <p className="mt-1 text-xs font-medium text-destructive">{children}</p>
}

export function formatDate(value: string) {
  return new Date(value).toLocaleDateString("en", { day: "2-digit", month: "short", year: "numeric" })
}
