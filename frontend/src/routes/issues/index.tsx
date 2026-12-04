import { createFileRoute } from "@tanstack/react-router"
import { IssuesView } from "@/components/IssuesView"

function IssuesPage() {
  return <IssuesView />
}

export const Route = createFileRoute("/issues/")({ component: IssuesPage })
