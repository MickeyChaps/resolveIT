import { createFileRoute } from "@tanstack/react-router"
import { DashboardView } from "@/components/DashboardView"

function MyDashboardPage() {
  return <DashboardView mine />
}

export const Route = createFileRoute("/my-dashboard")({ component: MyDashboardPage })
