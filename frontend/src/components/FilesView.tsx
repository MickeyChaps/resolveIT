import { useMemo, useState } from "react"
import { createColumnHelper } from "@tanstack/react-table"
import { Download, Eye, Search, X } from "lucide-react"
import { useDownloadFileMutation, useFilesQuery } from "@/hooks"
import type { FileRecord } from "@/schemas"
import { DataTable, resolveITTableFeatures } from "./DataTable"
import { PageTitle, QueryError, QueryLoading } from "./Primitives"

const column = createColumnHelper<typeof resolveITTableFeatures, FileRecord>()

export function FilesView({ mine = false }: { mine?: boolean }) {
  const query = useFilesQuery(mine)
  const downloadMutation = useDownloadFileMutation()
  const { isPending: isDownloadPending, mutate: download } = downloadMutation
  const [search, setSearch] = useState("")
  const [type, setType] = useState("ALL")
  const [selectedFile, setSelectedFile] = useState<FileRecord | null>(null)

  const source = useMemo(() => {
    return (query.data ?? []).filter((file) =>
      file.name.toLowerCase().includes(search.toLowerCase())
      && (type === "ALL" || file.type === type),
    )
  }, [query.data, search, type])

  const columns = useMemo(() => column.columns([
    column.accessor("name", {
      header: "File name",
      cell: ({ row, getValue }) => (
        <button type="button" className="flex min-w-[225px] items-center gap-3 text-left hover:text-primary" onClick={() => setSelectedFile(row.original)}>
          <span className="grid size-8 shrink-0 place-items-center rounded-md bg-[#d3e6e9] text-[9px] font-bold text-primary">
            {row.original.type}
          </span>
          <span className="font-semibold">{getValue()}</span>
        </button>
      ),
    }),
    column.accessor("type", { header: "Type" }),
    column.accessor("date_exported", { header: "Date exported" }),
    column.accessor("size", { header: "Size" }),
    column.accessor("exported_by", { header: "Exported by" }),
    column.display({
      id: "download",
      header: "",
      cell: ({ row }) => (
        <button
          type="button"
          className="inline-flex h-8 items-center gap-2 rounded-md border border-border px-3 text-xs hover:bg-muted"
          disabled={isDownloadPending}
          onClick={() => download(row.original)}
        >
          <Download size={13} /> Download
        </button>
      ),
    }),
  ]), [download, isDownloadPending])

  if (query.isPending) return <QueryLoading label="Loading files..." />
  if (query.error) return <QueryError message="Unable to load exported reports. Check your API configuration and try again." />
  return (
    <>
      <PageTitle
        title="File Management"
        description="All exported reports live here"
        action={mine ? <span className="pt-2 text-xs text-muted-foreground">Your personal exports</span> : <span className="pt-2 text-xs text-muted-foreground">Reports from your entire team</span>}
      />
      <div className="mb-5 flex flex-wrap items-center gap-3">
        <label className="flex h-9 min-w-[200px] flex-1 items-center gap-2 rounded-md border border-border bg-card px-3 text-muted-foreground focus-within:ring-2 focus-within:ring-ring/40">
          <Search size={15} />
          <input
            className="w-full bg-transparent text-xs outline-none placeholder:text-muted-foreground"
            placeholder="Search reports by name"
            aria-label="Search reports"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <select className="h-9 min-w-[135px] rounded-md border border-border bg-card px-3 text-xs" aria-label="Filter file types" value={type} onChange={(event) => setType(event.target.value)}>
          <option value="ALL">All file types</option>
          <option value="CSV">CSV</option>
        </select>
        <span className="ml-auto text-xs">{query.data?.length ?? 0} available exports</span>
      </div>
      {downloadMutation.error && <p className="mb-3 text-xs font-medium text-destructive" role="alert">The CSV download failed. Please try again.</p>}
      <DataTable key={`${search}:${type}:${mine}`} columns={columns} data={source} emptyText="No reports match your filters." />

      {selectedFile && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-black/35 p-4" onClick={() => setSelectedFile(null)}>
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="file-preview-title"
            className="w-full max-w-lg rounded-xl bg-card p-6 shadow-2xl"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-start justify-between">
              <div>
                <h2 id="file-preview-title" className="font-bold">Report preview</h2>
                <p className="mt-1 text-sm text-muted-foreground">{selectedFile.name}</p>
              </div>
              <button type="button" aria-label="Close preview" onClick={() => setSelectedFile(null)} className="rounded-md p-1 hover:bg-muted"><X size={18} /></button>
            </div>
            <div className="my-5 grid h-48 place-items-center rounded-lg border border-dashed border-border bg-background text-center text-sm text-muted-foreground">
              <div><Eye className="mx-auto mb-2" size={25} /><p>{selectedFile.type} · {selectedFile.size}</p><p className="mt-1 text-xs">A fresh report will be generated from the current database records.</p></div>
            </div>
            <div className="flex justify-end">
              <button type="button" disabled={downloadMutation.isPending} className="inline-flex h-9 items-center gap-2 rounded-md bg-primary px-4 text-xs text-primary-foreground disabled:opacity-60" onClick={() => downloadMutation.mutate(selectedFile)}>
                <Download size={14} /> Download
              </button>
            </div>
          </section>
        </div>
      )}
    </>
  )
}
