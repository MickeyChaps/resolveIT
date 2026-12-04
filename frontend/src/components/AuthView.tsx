import { useState, type FormEvent, type ReactNode } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import { isAxiosError } from "axios"
import { LockKeyhole, ShieldCheck } from "lucide-react"
import {
  UserSignupSchema,
} from "@/schemas"
import {
  useForgotPasswordMutation,
  useLoginMutation,
  useResetPasswordMutation,
  useUserSignupMutation,
} from "@/hooks"

type AuthMode = "login" | "signup" | "forgot" | "reset"
type AccountType = "user" | "agent"

const fieldClass = "mt-1.5 h-11 w-full rounded-md border border-border bg-background px-3 text-sm outline-none transition focus:border-primary focus:ring-2 focus:ring-ring/30"

export function AuthView({ mode }: { mode: AuthMode }) {
  const navigate = useNavigate()
  const loginMutation = useLoginMutation()
  const signupMutation = useUserSignupMutation()
  const forgotMutation = useForgotPasswordMutation()
  const resetMutation = useResetPasswordMutation()
  const [accountType, setAccountType] = useState<AccountType>("user")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [confirmPassword, setConfirmPassword] = useState("")
  const [firstName, setFirstName] = useState("")
  const [lastName, setLastName] = useState("")
  const [sent, setSent] = useState(false)
  const [formError, setFormError] = useState("")

  const title = {
    login: "Welcome back",
    signup: "Create your account",
    forgot: "Reset your password",
    reset: "Choose a new password",
  }[mode]
  const subtitle = {
    login: "Sign in to your ResolveIT account.",
    signup: "Create an account to submit and track support requests.",
    forgot: "We'll send reset instructions if the account exists.",
    reset: "Use a new password with at least 8 characters.",
  }[mode]

  const submitLogin = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setFormError("")
    try {
      const result = await loginMutation.mutateAsync({ accountType, email, password })
      await navigate({ to: "user" in result ? "/my-dashboard" : "/" })
    } catch (error) {
      setFormError(errorMessage(error, "Unable to sign in. Check your details and try again."))
    }
  }

  const submitSignup = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setFormError("")
    if (password !== confirmPassword) {
      setFormError("Passwords do not match.")
      return
    }
    const result = UserSignupSchema.safeParse({
      first_name: firstName,
      last_name: lastName,
      email,
      password,
    })
    if (!result.success) {
      setFormError(result.error.issues[0]?.message ?? "Check the form fields.")
      return
    }
    try {
      await signupMutation.mutateAsync(result.data)
      await navigate({ to: "/my-dashboard" })
    } catch (error) {
      setFormError(errorMessage(error, "Unable to create your account."))
    }
  }

  const submitForgot = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setFormError("")
    try {
      await forgotMutation.mutateAsync({ accountType, email })
      setSent(true)
    } catch (error) {
      setFormError(errorMessage(error, "Unable to send reset instructions."))
    }
  }

  const submitReset = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setFormError("")
    if (password.length < 8) {
      setFormError("Use at least 8 characters.")
      return
    }
    if (password !== confirmPassword) {
      setFormError("Passwords do not match.")
      return
    }
    const token = new URLSearchParams(window.location.search).get("token") ?? ""
    if (!token) {
      setFormError("This reset link is invalid or has expired.")
      return
    }
    try {
      await resetMutation.mutateAsync({
        token,
        password,
        confirmPassword,
      })
      await navigate({ to: "/login" })
    } catch (error) {
      setFormError(errorMessage(error, "Unable to reset the password. Request a new link."))
    }
  }

  return (
    <AuthFrame
      title={title}
      subtitle={subtitle}
      hideIntro={mode === "login"}
      hideIntroDetails={mode === "signup"}
      centerTitle={mode === "signup"}
    >
      {mode === "login" && (
        <form className="space-y-4" onSubmit={submitLogin}>
          <AccountTypePicker value={accountType} onChange={setAccountType} />
          <label className="block text-xs font-semibold" htmlFor="login-email">
            Email
            <input id="login-email" className={fieldClass} type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
          </label>
          <label className="block text-xs font-semibold" htmlFor="login-password">
            Password
            <input id="login-password" className={fieldClass} type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
          </label>
          <Link className="block text-right text-xs font-medium text-primary hover:underline" to="/forgot-password">
            Forgot password?
          </Link>
          {formError && <p className="text-xs text-destructive" role="alert">{formError}</p>}
          <SubmitButton busy={loginMutation.isPending}>Sign in</SubmitButton>
          <p className="text-center text-xs text-muted-foreground">
            New to ResolveIT? <Link className="font-semibold text-primary hover:underline" to="/signup">Create an account</Link>
          </p>
        </form>
      )}

      {mode === "signup" && (
        <form className="space-y-4" onSubmit={submitSignup}>
          <div className="grid grid-cols-2 gap-3">
            <label className="block text-xs font-semibold" htmlFor="signup-first-name">
              First name
              <input id="signup-first-name" className={fieldClass} autoComplete="given-name" required value={firstName} onChange={(event) => setFirstName(event.target.value)} />
            </label>
            <label className="block text-xs font-semibold" htmlFor="signup-last-name">
              Last name
              <input id="signup-last-name" className={fieldClass} autoComplete="family-name" required value={lastName} onChange={(event) => setLastName(event.target.value)} />
            </label>
          </div>
          <label className="block text-xs font-semibold" htmlFor="signup-email">
            Email
            <input id="signup-email" className={fieldClass} type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
          </label>
          <label className="block text-xs font-semibold" htmlFor="signup-password">
            Password
            <input id="signup-password" className={fieldClass} type="password" autoComplete="new-password" minLength={8} required value={password} onChange={(event) => setPassword(event.target.value)} />
          </label>
          <label className="block text-xs font-semibold" htmlFor="signup-confirm-password">
            Confirm password
            <input id="signup-confirm-password" className={fieldClass} type="password" autoComplete="new-password" minLength={8} required value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} />
          </label>
          {formError && <p className="text-xs text-destructive" role="alert">{formError}</p>}
          <SubmitButton busy={signupMutation.isPending}>Create account</SubmitButton>
          <p className="text-center text-xs text-muted-foreground">
            Already registered? <Link className="font-semibold text-primary hover:underline" to="/login">Sign in</Link>
          </p>
        </form>
      )}

      {mode === "forgot" && (
        sent ? (
          <div className="space-y-4">
            <p className="rounded-md border border-border bg-background p-3 text-sm leading-6">
              If that account exists, your reset request was received. Check your inbox and spam folder; if no email arrives, contact support.
            </p>
            <Link className="block text-center text-sm font-semibold text-primary hover:underline" to="/login">Return to sign in</Link>
          </div>
        ) : (
          <form className="space-y-4" onSubmit={submitForgot}>
            <AccountTypePicker value={accountType} onChange={setAccountType} />
            <label className="block text-xs font-semibold" htmlFor="forgot-email">
              Email
              <input id="forgot-email" className={fieldClass} type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
            </label>
            {formError && <p className="text-xs text-destructive" role="alert">{formError}</p>}
            <SubmitButton busy={forgotMutation.isPending}>Send reset instructions</SubmitButton>
            <p className="text-center text-xs text-muted-foreground">
              <Link className="font-semibold text-primary hover:underline" to="/login">Return to sign in</Link>
            </p>
          </form>
        )
      )}

      {mode === "reset" && (
        <form className="space-y-4" onSubmit={submitReset}>
          <label className="block text-xs font-semibold" htmlFor="reset-password">
            New password
            <input id="reset-password" className={fieldClass} type="password" autoComplete="new-password" minLength={8} required value={password} onChange={(event) => setPassword(event.target.value)} />
          </label>
          <label className="block text-xs font-semibold" htmlFor="reset-confirm-password">
            Confirm new password
            <input id="reset-confirm-password" className={fieldClass} type="password" autoComplete="new-password" minLength={8} required value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} />
          </label>
          {formError && <p className="text-xs text-destructive" role="alert">{formError}</p>}
          <SubmitButton busy={resetMutation.isPending}>Update password</SubmitButton>
        </form>
      )}
    </AuthFrame>
  )
}

function AuthFrame({
  title,
  subtitle,
  hideIntro = false,
  hideIntroDetails = false,
  centerTitle = false,
  children,
}: {
  title: string
  subtitle: string
  hideIntro?: boolean
  hideIntroDetails?: boolean
  centerTitle?: boolean
  children: ReactNode
}) {
  return (
    <main className="relative grid min-h-screen place-items-center overflow-hidden bg-background px-4 py-10">
      <div aria-hidden className="absolute -left-32 -top-32 size-96 rounded-full bg-primary/10 blur-3xl" />
      <div aria-hidden className="absolute -bottom-40 -right-32 size-[30rem] rounded-full bg-[#65aab7]/15 blur-3xl" />
      <section className="relative w-full max-w-[440px] rounded-2xl border border-border bg-card p-7 shadow-[var(--resolveit-shadow)] sm:p-9">
        <Link to="/login" className="mx-auto mb-8 flex w-fit items-center justify-center gap-3">
          <span className="grid size-11 place-items-center rounded-xl bg-sidebar text-lg font-bold text-sidebar-foreground">R</span>
          <span className="text-sm font-bold tracking-tight">ResolveIT</span>
        </Link>
        {hideIntro ? (
          <h1 className="sr-only">Sign in</h1>
        ) : (
          <div className="mb-7">
            {!hideIntroDetails && (
              <div className="mb-4 grid size-11 place-items-center rounded-full bg-secondary text-primary">
                {title.includes("password") ? <LockKeyhole size={20} /> : <ShieldCheck size={21} />}
              </div>
            )}
            <h1 className={`text-2xl font-bold tracking-tight ${centerTitle ? "text-center" : ""}`}>{title}</h1>
            {!hideIntroDetails && (
              <p className="mt-2 text-sm leading-6 text-muted-foreground">{subtitle}</p>
            )}
          </div>
        )}
        {children}
      </section>
      <p className="absolute bottom-4 text-[11px] text-muted-foreground">ResolveIT · IT service management</p>
    </main>
  )
}

function AccountTypePicker({
  value,
  onChange,
}: {
  value: AccountType
  onChange: (value: AccountType) => void
}) {
  return (
    <fieldset>
      <legend className="mb-2 text-xs font-semibold">Sign in as</legend>
      <div className="grid grid-cols-2 gap-2 rounded-lg bg-secondary/70 p-1">
        {(["user", "agent"] as const).map((type) => (
          <button
            key={type}
            type="button"
            aria-pressed={value === type}
            onClick={() => onChange(type)}
            className={`h-9 rounded-md text-xs font-medium capitalize transition ${value === type ? "bg-card text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"}`}
          >
            {type}
          </button>
        ))}
      </div>
    </fieldset>
  )
}

function SubmitButton({ busy, children }: { busy: boolean; children: ReactNode }) {
  return (
    <button
      type="submit"
      disabled={busy}
      className="h-11 w-full rounded-md bg-primary text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-60"
    >
      {busy ? "Please wait..." : children}
    </button>
  )
}

function errorMessage(error: unknown, fallback: string): string {
  if (isAxiosError(error)) {
    const detail: unknown = error.response?.data?.detail
    if (typeof detail === "string") return detail
  }
  return fallback
}
