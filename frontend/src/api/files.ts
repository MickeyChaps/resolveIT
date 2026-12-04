import { apiClient, isMockMode } from "./client"
import { FilesSchema, IssuesSchema, ReportResponseSchema, type FileRecord } from "@/schemas"
import { mockFiles } from "./mockData"

export async function getFiles(mine = false): Promise<FileRecord[]> {
  if (isMockMode) {
    return FilesSchema.parse(mockFiles.filter((file) => !mine || file.is_personal))
  }

  const response = await apiClient.get<unknown>(
    mine ? "/tickets/all-tickets" : "/reports",
  )
  const count = mine
    ? IssuesSchema.parse(response.data).length
    : ReportResponseSchema.parse(response.data).summary.total_tickets
  const file = {
    id: mine ? "my-current-tickets" : "team-current-tickets",
    name: mine ? "My tickets.csv" : "Team ticket report.csv",
    type: "CSV" as const,
    date_exported: "Available now",
    size: `${count} issues`,
    exported_by: "ResolveIT",
    download_url: mine ? "/tickets/export" : "/reports/export?format=csv",
    is_personal: mine,
  }
  return FilesSchema.parse([file])
}

export async function downloadFile(file: FileRecord): Promise<void> {
  if (!file.download_url) {
    throw new Error("This file does not have a download endpoint.")
  }
  const response = await apiClient.get<Blob>(file.download_url, {
    responseType: "blob",
  })
  const url = URL.createObjectURL(response.data)
  const anchor = document.createElement("a")
  anchor.href = url
  anchor.download = file.name
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
