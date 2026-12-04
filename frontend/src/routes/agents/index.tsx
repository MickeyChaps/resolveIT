import { createFileRoute } from "@tanstack/react-router"
import { AgentsView } from "@/components/AgentsView"

function AgentsPage() {
  return <AgentsView />
}

export const Route = createFileRoute("/agents/")({ component: AgentsPage })
