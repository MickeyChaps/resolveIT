import { createFileRoute } from "@tanstack/react-router"
import { CreateIssueView } from "@/components/CreateIssueView"

function AlternateNewIssuePage() {
  return <CreateIssueView mine />
}

export const Route = createFileRoute("/my-issues/new")({ component: AlternateNewIssuePage })
