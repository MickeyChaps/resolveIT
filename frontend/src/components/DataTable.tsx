import { useState } from "react"
import {
  createPaginatedRowModel,
  createSortedRowModel,
  flexRender,
  rowPaginationFeature,
  rowSortingFeature,
  tableFeatures,
  useTable,
  type ColumnDef,
  type PaginationState,
  type RowData,
  type SortingState,
} from "@tanstack/react-table"
import { ChevronLeft, ChevronRight, ChevronsUpDown } from "lucide-react"

export const resolveITTableFeatures = tableFeatures({
  rowSortingFeature,
  rowPaginationFeature,
  sortedRowModel: createSortedRowModel(),
  paginatedRowModel: createPaginatedRowModel(),
})

export function DataTable<T extends RowData>({
  columns,
  data,
  emptyText = "No records found.",
  pageSize = 6,
}: {
  columns: ColumnDef<typeof resolveITTableFeatures, T, any>[]
  data: T[]
  emptyText?: string
  pageSize?: number
}) {
  const [sorting, setSorting] = useState<SortingState>([])
  const [pagination, setPagination] = useState<PaginationState>({ pageIndex: 0, pageSize })
  const table = useTable({
    features: resolveITTableFeatures,
    data,
    columns,
    state: { sorting, pagination },
    onSortingChange: setSorting,
    onPaginationChange: setPagination,
  })

  return (
    <div className="overflow-hidden rounded-lg bg-card shadow-sm">
      <div className="app-scrollbar overflow-x-auto">
        <table className="w-full min-w-[780px] border-collapse text-left text-xs">
          <thead className="text-[11px] text-muted-foreground">
            {table.getHeaderGroups().map((group) => (
              <tr key={group.id}>
                {group.headers.map((header) => (
                  <th className="px-4 py-4 font-semibold" key={header.id}>
                    {header.isPlaceholder ? null : (
                      <button
                        type="button"
                        className={`inline-flex items-center gap-1 ${header.column.getCanSort() ? "cursor-pointer hover:text-foreground" : "cursor-default"}`}
                        onClick={header.column.getToggleSortingHandler()}
                      >
                        {flexRender(header.column.columnDef.header, header.getContext())}
                        {header.column.getCanSort() && <ChevronsUpDown size={12} />}
                      </button>
                    )}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.length ? table.getRowModel().rows.map((row) => (
              <tr className="border-t border-border/70 hover:bg-white/25" key={row.id}>
                {row.getAllCells().map((cell) => (
                  <td className="px-4 py-3.5 align-middle" key={cell.id}>
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            )) : (
              <tr>
                <td className="px-4 py-12 text-center text-sm text-muted-foreground" colSpan={columns.length}>
                  {emptyText}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between border-t border-border/70 px-4 py-3 text-[11px] text-muted-foreground">
        <span>
          Showing {table.getRowModel().rows.length ? table.state.pagination.pageIndex * pageSize + 1 : 0}–
          {table.state.pagination.pageIndex * pageSize + table.getRowModel().rows.length} of {data.length}
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            className="rounded-md border border-border p-1.5 hover:bg-muted disabled:opacity-40"
            aria-label="Previous page"
            disabled={!table.getCanPreviousPage()}
            onClick={() => table.previousPage()}
          >
            <ChevronLeft size={14} />
          </button>
          <span>{table.state.pagination.pageIndex + 1} / {Math.max(1, table.getPageCount())}</span>
          <button
            type="button"
            className="rounded-md border border-border p-1.5 hover:bg-muted disabled:opacity-40"
            aria-label="Next page"
            disabled={!table.getCanNextPage()}
            onClick={() => table.nextPage()}
          >
            <ChevronRight size={14} />
          </button>
        </div>
      </div>
    </div>
  )
}
