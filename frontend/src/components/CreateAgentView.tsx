import { useState } from "react"
import { useNavigate } from "@tanstack/react-router"
import { X } from "lucide-react"
import { useCreateAgentMutation } from "@/hooks"
import { CreateAgentSchema } from "@/schemas"
import { FieldError } from "./Primitives"

const fieldClass = "w-full rounded-md border border-border bg-[#f6fbfb] px-3 py-2.5 text-sm text-foreground outline-none placeholder:text-muted-foreground focus:border-primary focus:ring-2 focus:ring-ring/30"

export function CreateAgentView() {
  const navigate = useNavigate()
  const mutation = useCreateAgentMutation()
  const [values, setValues] = useState({
    fullName: "",
    email: "",
    password: "",
    is_active: true,
  })
  const [errors, setErrors] = useState<Record<string, string>>({})

  const close = () => void navigate({ to: "/agents" })
  const submit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setErrors({})
    const [first_name = "", ...lastNames] = values.fullName.trim().split(/\s+/)
    const result = CreateAgentSchema.safeParse({
      first_name,
      last_name: lastNames.join(" "),
      email: values.email,
      password: values.password,
      is_active: values.is_active,
    })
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
      <section role="dialog" aria-modal="true" aria-labelledby="create-agent-title" className="my-auto w-full max-w-[500px] rounded-lg bg-card p-6 shadow-[0_12px_40px_rgba(0,0,0,0.16)] sm:p-7">
        <div className="flex items-start justify-between">
          <div>
            <h1 id="create-agent-title" className="text-lg font-bold">Create Agent</h1>
            <p className="mt-1 text-xs text-muted-foreground">Add a support specialist to your team.</p>
          </div>
          <button type="button" aria-label="Close dialog" onClick={close} className="rounded-md border border-border p-1.5 hover:bg-muted"><X size={15} /></button>
        </div>
        <form className="mt-5 space-y-3" onSubmit={submit} noValidate>
          <label htmlFor="agent-name" className="block text-xs font-semibold">Full name *
            <input id="agent-name" className={`${fieldClass} mt-1.5 font-normal`} placeholder="e.g. Chipo Ndlovu" value={values.fullName} onChange={(event) => setValues({ ...values, fullName: event.target.value })} />
            <FieldError>{errors.first_name || errors.last_name}</FieldError>
          </label>
          <label htmlFor="agent-email" className="block text-xs font-semibold">Email *
            <input id="agent-email" type="email" className={`${fieldClass} mt-1.5 font-normal`} placeholder="name@company.com" value={values.email} onChange={(event) => setValues({ ...values, email: event.target.value })} />
            <FieldError>{errors.email}</FieldError>
          </label>
          <label htmlFor="agent-password" className="block text-xs font-semibold">Initial password *
            <input id="agent-password" type="password" autoComplete="new-password" className={`${fieldClass} mt-1.5 font-normal`} placeholder="At least 8 characters" value={values.password} onChange={(event) => setValues({ ...values, password: event.target.value })} />
            <FieldError>{errors.password}</FieldError>
          </label>
          <div>
            <p className="text-xs font-semibold">Status</p>
            <label className="mt-2 inline-flex cursor-pointer items-center gap-2 text-xs">
              <input
                type="checkbox"
                checked={values.is_active}
                onChange={(event) => setValues({ ...values, is_active: event.target.checked })}
                className="peer sr-only"
              />
              <span className="relative h-[18px] w-8 rounded-full bg-[#9aafb3] transition peer-checked:bg-primary after:absolute after:left-[2px] after:top-[2px] after:size-[14px] after:rounded-full after:bg-white after:transition peer-checked:after:translate-x-[14px]" />
              Active
            </label>
            <p className="mt-1 text-[10px] text-muted-foreground">Active agents can be assigned issues.</p>
          </div>
          {mutation.error && <p role="alert" className="text-xs text-destructive">The agent could not be created. Please try again.</p>}
          <div className="flex justify-between gap-4 pt-2 sm:px-3">
            <button type="button" onClick={close} className="h-9 rounded-md border border-border px-4 text-xs hover:bg-muted">Cancel</button>
            <button type="submit" disabled={mutation.isPending} className="h-9 min-w-[92px] rounded-md bg-primary px-5 text-xs font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-60">
              {mutation.isPending ? "Creating..." : "Create"}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}
