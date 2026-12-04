import { useState } from "react"
import { useNavigate } from "@tanstack/react-router"
import { X } from "lucide-react"
import { useCreateIssueMutation } from "@/hooks"
import { CreateIssueSchema } from "@/schemas"
import { FieldError } from "./Primitives"

const fieldClass = "w-full rounded-md border border-border bg-[#f6fbfb] px-3 py-2.5 text-sm text-foreground outline-none placeholder:text-muted-foreground focus:border-primary focus:ring-2 focus:ring-ring/30"

export function CreateIssueView({ mine = false }: { mine?: boolean }) {
  const navigate = useNavigate()
  const mutation = useCreateIssueMutation()
  const [values, setValues] = useState({ title: "", description: "", category: "", priority: "" })
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [attachmentName, setAttachmentName] = useState("")

  const close = () => {
    void navigate({ to: mine ? "/my-issues" : "/issues" })
  }

  const submit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setErrors({})
    const result = CreateIssueSchema.safeParse(values)
    if (!result.success) {
      setErrors(Object.fromEntries(result.error.issues.map((issue) => [String(issue.path[0]), issue.message])))
      return
    }
    mutation.mutate(result.data, { onSuccess: close })
  }

  return (
    <div className="issue-modal-backdrop fixed inset-0 z-40 grid place-items-center overflow-y-auto p-4" onMouseDown={(event) => {
      if (event.target === event.currentTarget) close()
    }}>
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="create-issue-title"
        className="my-auto w-full max-w-[500px] rounded-lg bg-card p-6 shadow-[0_12px_40px_rgba(0,0,0,0.16)] sm:p-7"
      >
        <div className="flex items-start justify-between">
          <div>
            <h1 id="create-issue-title" className="text-lg font-bold">Create Issue</h1>
            <p className="mt-1 text-xs text-muted-foreground">Tell us what you need help with.</p>
          </div>
          <button type="button" aria-label="Close dialog" onClick={close} className="rounded-md border border-border p-1.5 hover:bg-muted"><X size={15} /></button>
        </div>

        <form className="mt-5 space-y-3.5" onSubmit={submit} noValidate>
          <label className="block text-xs font-semibold" htmlFor="issue-title">Title *
            <input id="issue-title" className={`${fieldClass} mt-1.5 font-normal`} placeholder="Briefly describe your issue" value={values.title} onChange={(event) => setValues({ ...values, title: event.target.value })} />
            <FieldError>{errors.title}</FieldError>
          </label>
          <label className="block text-xs font-semibold" htmlFor="issue-description">Description *
            <textarea id="issue-description" className={`${fieldClass} mt-1.5 min-h-[78px] resize-y font-normal`} placeholder="What happened? Include any helpful details." value={values.description} onChange={(event) => setValues({ ...values, description: event.target.value })} />
            <FieldError>{errors.description}</FieldError>
          </label>
          <label className="block text-xs font-semibold" htmlFor="issue-category">Category *
            <select id="issue-category" className={`${fieldClass} mt-1.5 font-normal`} value={values.category} onChange={(event) => setValues({ ...values, category: event.target.value })}>
              <option value="">Select category</option>
              <option value="NETWORK">Network</option>
              <option value="HARDWARE">Laptops / Hardware</option>
              <option value="CYBER">Cyber</option>
            </select>
            <FieldError>{errors.category}</FieldError>
          </label>
          <label className="block text-xs font-semibold" htmlFor="issue-priority">Priority *
            <select id="issue-priority" className={`${fieldClass} mt-1.5 font-normal`} value={values.priority} onChange={(event) => setValues({ ...values, priority: event.target.value })}>
              <option value="">Select priority</option>
              <option value="HIGH">High</option>
              <option value="MEDIUM">Medium</option>
              <option value="LOW">Low</option>
            </select>
            <FieldError>{errors.priority}</FieldError>
          </label>
          <label className="block text-xs font-semibold" htmlFor="issue-attachment">Attachments (optional)
            <span className="mt-1.5 flex min-h-[54px] cursor-pointer flex-col justify-center rounded-md border border-dashed border-border bg-[#f6fbfb] px-3 py-2 font-normal hover:border-primary">
              <span className="text-xs text-primary">{attachmentName || "Click to upload or drag and drop"}</span>
              <span className="mt-1 text-[10px] text-muted-foreground">PNG, JPG or PDF · up to 10 MB</span>
              <input id="issue-attachment" type="file" accept=".png,.jpg,.jpeg,.pdf" className="sr-only" onChange={(event) => setAttachmentName(event.target.files?.[0]?.name ?? "")} />
            </span>
          </label>
          {mutation.error && <p role="alert" className="text-xs text-destructive">The issue could not be submitted. Please try again.</p>}
          <div className="flex justify-between gap-4 pt-1.5 sm:px-5">
            <button type="button" onClick={close} className="h-9 rounded-md border border-border px-4 text-xs hover:bg-muted">Cancel</button>
            <button type="submit" disabled={mutation.isPending} className="h-9 min-w-[96px] rounded-md bg-primary px-5 text-xs font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-60">
              {mutation.isPending ? "Submitting..." : "Submit"}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}
