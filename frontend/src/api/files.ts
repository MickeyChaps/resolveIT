import { isMockMode } from "./client"
import { FilesSchema, IssuesSchema, ReportResponseSchema, type FileRecord } from "@/schemas"
import { mockFiles } from "./mockData"
import { request } from "@/lib/requests"

export async function getFiles(mine = false): Promise<FileRecord[]> {
  if (isMockMode) {
    return FilesSchema.parse(mockFiles.filter((file) => !mine || file.isPersonal))
  }

  const count = mine
    ? (await request({ method: "GET", url: "/tickets/all-tickets" }, IssuesSchema)).length
    : (await request({ method: "GET", url: "/reports" }, ReportResponseSchema)).summary.totalTickets
  const file = {
    id: mine ? "my-current-tickets" : "team-current-tickets",
    name: mine ? "My tickets.csv" : "Team ticket report.csv",
    type: "CSV" as const,
    dateExported: "Available now",
    size: `${count} issues`,
    exportedBy: "ResolveIT",
    downloadUrl: mine ? "/tickets/export" : "/reports/export?format=csv",
    isPersonal: mine,
  }
  return FilesSchema.parse([file])
}

export async function downloadFile(file: FileRecord): Promise<void> {
  if (!file.downloadUrl) {
    throw new Error("This file does not have a download endpoint.")
  }
  const blob = await request<Blob>({
    method: "GET",
    url: file.downloadUrl,
    responseType: "blob",
  })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement("a")
  anchor.href = url
  anchor.download = file.name
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
