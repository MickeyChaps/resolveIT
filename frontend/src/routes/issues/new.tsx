import { createFileRoute } from "@tanstack/react-router"
import { CreateIssueView } from "@/components/CreateIssueView"

function NewIssuePage() {
  return <CreateIssueView />
}

export const Route = createFileRoute("/issues/new")({ component: NewIssuePage })
