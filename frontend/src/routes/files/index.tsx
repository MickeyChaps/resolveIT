import { createFileRoute } from "@tanstack/react-router"
import { FilesView } from "@/components/FilesView"

function FilesPage() {
  return <FilesView />
}

export const Route = createFileRoute("/files/")({ component: FilesPage })
