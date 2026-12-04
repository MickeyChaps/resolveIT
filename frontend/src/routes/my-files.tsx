import { createFileRoute } from "@tanstack/react-router"
import { FilesView } from "@/components/FilesView"

function MyFilesPage() {
  return <FilesView mine />
}

export const Route = createFileRoute("/my-files")({ component: MyFilesPage })
