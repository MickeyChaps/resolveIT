import { Navigate, Outlet, createRootRoute, useRouterState } from "@tanstack/react-router"
import { AppShell } from "@/components/AppShell"
import { useSessionQuery } from "@/hooks"

const publicPaths = ["/login", "/agent-signup", "/forgot-password", "/reset-password"]

function RootLayout() {
  const pathname = useRouterState({ select: (state) => state.location.pathname })
  const isPublic = publicPaths.includes(pathname)
  const sessionQuery = useSessionQuery(!isPublic)

  if (isPublic) return <Outlet />
  if (sessionQuery.isPending) {
    return <main className="grid min-h-screen place-items-center text-sm text-muted-foreground">Loading your workspace...</main>
  }
  if (sessionQuery.error) {
    return (
      <main className="grid min-h-screen place-items-center p-6">
        <div className="max-w-md rounded-xl border border-border bg-card p-6 text-center">
          <h1 className="font-semibold">Unable to connect to ResolveIT</h1>
          <p className="mt-2 text-sm text-muted-foreground">Check that the API and database are running, then retry.</p>
          <button type="button" className="mt-4 rounded-md bg-primary px-4 py-2 text-sm text-primary-foreground" onClick={() => void sessionQuery.refetch()}>
            Retry
          </button>
        </div>
      </main>
    )
  }
  if (!sessionQuery.data) return <Navigate to="/login" replace />

  const session = sessionQuery.data
  if (session.actor_type === "user") {
    if (!pathname.startsWith("/my-")) return <Navigate to="/my-dashboard" replace />
  } else {
    if (pathname.startsWith("/my-")) return <Navigate to="/" replace />
    if (pathname === "/agents/new" && session.agent.role !== "SENIOR_AGENT") {
      return <Navigate to="/agents" replace />
    }
  }

  return (
    <AppShell session={session}>
      <Outlet />
    </AppShell>
  )
}

export const Route = createRootRoute({ component: RootLayout })
