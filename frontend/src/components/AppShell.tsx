import { useState, type ReactNode } from "react"
import {
  FileText,
  LayoutDashboard,
  ListChecks,
  Menu,
  Search,
  UsersRound,
  X,
} from "lucide-react"
import { Link, useNavigate, useRouterState } from "@tanstack/react-router"
import { useLogoutMutation } from "@/hooks"
import type { Session } from "@/schemas"

const adminItems = [
  { to: "/", label: "Dashboard", Icon: LayoutDashboard },
  { to: "/issues", label: "Issues", Icon: ListChecks },
  { to: "/agents", label: "Agents", Icon: UsersRound },
  { to: "/files", label: "Files", Icon: FileText },
] as const

const userItems = [
  { to: "/my-dashboard", label: "Dashboard", Icon: LayoutDashboard },
  { to: "/my-issues", label: "Issues", Icon: ListChecks },
  { to: "/my-files", label: "Files", Icon: FileText },
] as const

export function AppShell({
  children,
  session,
}: {
  children: ReactNode
  session: Session
}) {
  const pathname = useRouterState({ select: (state) => state.location.pathname })
  const navigate = useNavigate()
  const logoutMutation = useLogoutMutation()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [logoutError, setLogoutError] = useState("")
  const isUser = session.actor_type === "user"
  const actor = isUser ? session.user : session.agent
  const fullName = `${actor.first_name} ${actor.last_name}`
  const initials = `${actor.first_name[0] ?? ""}${actor.last_name[0] ?? ""}`.toUpperCase()
  const items = isUser ? userItems : adminItems
  const signOut = async () => {
    setLogoutError("")
    try {
      await logoutMutation.mutateAsync()
      await navigate({ to: "/login" })
    } catch {
      setLogoutError("Unable to sign out. Please try again.")
    }
  }

  const navigation = (
    <>
      <div className="mb-10 flex h-16 items-center justify-center">
        <div className="grid size-12 place-items-center rounded-2xl bg-white/10 text-lg font-bold tracking-tight text-white">
          R
        </div>
      </div>
      <nav className="flex flex-col gap-3" aria-label="Main navigation">
        {items.map(({ to, label, Icon }) => {
          const active = to === "/"
            ? pathname === "/" || pathname === "/my-dashboard"
            : pathname === to || pathname.startsWith(`${to}/`)
          return (
            <Link
              key={to}
              to={to}
              onClick={() => setMobileOpen(false)}
              className={`group flex min-h-[72px] flex-col items-center justify-center gap-1 rounded-xl text-[11px] transition ${
                active ? "bg-white/15 text-white" : "text-white/75 hover:bg-white/10 hover:text-white"
              }`}
              aria-current={active ? "page" : undefined}
            >
              <Icon size={24} strokeWidth={1.8} />
              <span>{label}</span>
            </Link>
          )
        })}
      </nav>
      <div className="mt-auto pb-5 text-center text-[10px] text-white/60">ResolveIT</div>
    </>
  )

  return (
    <div className="min-h-screen bg-background">
      <aside className="fixed inset-y-0 left-0 z-30 flex w-[102px] flex-col bg-sidebar px-3 max-md:hidden">
        {navigation}
      </aside>

      <header className="fixed left-[102px] right-0 top-0 z-20 flex h-[88px] items-center justify-between border-b border-border bg-card px-8 max-md:left-0 max-md:h-[72px] max-md:px-4">
        <div className="flex items-center gap-3">
          <button
            type="button"
            aria-label="Open navigation"
            className="hidden rounded-lg p-2 text-muted-foreground hover:bg-muted max-md:block"
            onClick={() => setMobileOpen(true)}
          >
            <Menu size={20} />
          </button>
          <label className="flex h-10 w-[min(360px,42vw)] items-center gap-3 rounded-full border border-border px-4 text-muted-foreground focus-within:ring-2 focus-within:ring-ring/40 max-md:w-[min(220px,48vw)]">
            <Search size={17} />
            <input
              className="w-full bg-transparent text-sm outline-none placeholder:text-muted-foreground/70"
              placeholder="Search..."
              aria-label="Search"
            />
          </label>
        </div>
        <div className="flex items-center gap-3">
          <div className="grid size-10 place-items-center rounded-full bg-[#d6b189] text-sm font-semibold text-[#2d3535]">
            {initials}
          </div>
          <div className="hidden text-sm font-medium sm:block">
            {fullName}
          </div>
          <button
            type="button"
            disabled={logoutMutation.isPending}
            onClick={() => void signOut()}
            className="rounded-md px-2 py-1 text-xs text-muted-foreground hover:bg-muted hover:text-foreground disabled:opacity-60"
          >
            {logoutMutation.isPending ? "Signing out..." : "Sign out"}
          </button>
        </div>
      </header>

      <main className="ml-[102px] min-h-screen px-8 pb-10 pt-[112px] max-md:ml-0 max-md:px-4 max-md:pb-24 max-md:pt-[92px]">
        {logoutError && <p className="mb-3 text-xs text-destructive" role="alert">{logoutError}</p>}
        {children}
      </main>

      <nav className="fixed inset-x-0 bottom-0 z-30 hidden grid-cols-4 border-t border-border bg-sidebar px-2 py-1 md:hidden">
        {items.map(({ to, label, Icon }) => {
          const active = to === "/" ? pathname === "/" : pathname === to || pathname.startsWith(`${to}/`)
          return (
            <Link
              key={to}
              to={to}
              className={`flex flex-col items-center gap-1 rounded-md py-2 text-[10px] ${
                active ? "text-white" : "text-white/65"
              }`}
            >
              <Icon size={19} />
              {label}
            </Link>
          )
        })}
      </nav>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 bg-black/35 md:hidden" onClick={() => setMobileOpen(false)}>
          <aside
            className="flex h-full w-[220px] flex-col bg-sidebar p-4"
            onClick={(event) => event.stopPropagation()}
          >
            <button
              type="button"
              aria-label="Close navigation"
              className="mb-4 self-end rounded-md p-2 text-white hover:bg-white/10"
              onClick={() => setMobileOpen(false)}
            >
              <X size={20} />
            </button>
            {navigation}
          </aside>
        </div>
      )}
    </div>
  )
}
