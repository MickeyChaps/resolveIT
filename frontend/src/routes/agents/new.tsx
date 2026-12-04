import { createFileRoute } from "@tanstack/react-router"
import { CreateAgentView } from "@/components/CreateAgentView"

function NewAgentPage() {
  return <CreateAgentView />
}

export const Route = createFileRoute("/agents/new")({ component: NewAgentPage })
