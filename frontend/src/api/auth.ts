import { request, UnauthorizedError } from "@/lib/requests"
import {
  AuthResponseSchema,
  SessionSchema,
  UserSignupSchema,
  type UserSignup,
  type Session,
} from "@/schemas"

export async function getSession(): Promise<Session | null> {
  try {
    return await request({ method: "GET", url: "/auth/me" }, SessionSchema)
  } catch (error) {
    if (error instanceof UnauthorizedError) return null
    throw error
  }
}

export async function login(
  accountType: "user" | "agent",
  email: string,
  password: string,
) {
  const path = accountType === "agent" ? "/auth/agent/login" : "/auth/login"
  return request({ method: "POST", url: path, data: { email, password } }, AuthResponseSchema)
}

export async function signupUser(input: UserSignup) {
  const parsed = UserSignupSchema.parse(input)
  return request({ method: "POST", url: "/auth/signup", data: parsed }, AuthResponseSchema)
}

export async function requestPasswordReset(
  accountType: "user" | "agent",
  email: string,
): Promise<void> {
  await request({
    method: "POST",
    url: "/auth/forgot-password",
    data: {
      accountType,
      email,
    },
  })
}

export async function resetPassword(
  token: string,
  newPassword: string,
  confirmPassword: string,
): Promise<void> {
  await request({
    method: "POST",
    url: "/auth/reset-password",
    data: {
      token,
      newPassword,
      confirmPassword,
    },
  })
}

export async function logout(): Promise<void> {
  await request({ method: "POST", url: "/auth/logout" })
}
