import { createFileRoute } from "@tanstack/react-router"
import { DashboardView } from "@/components/DashboardView"

function DashboardPage() {
  return <DashboardView />
}

export const Route = createFileRoute("/")({ component: DashboardPage })
