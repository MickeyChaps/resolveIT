import { createFileRoute } from "@tanstack/react-router"
import { IssuesView } from "@/components/IssuesView"

function MyIssuesPage() {
  return <IssuesView mine />
}

export const Route = createFileRoute("/my-issues/")({ component: MyIssuesPage })
