import { isAxiosError } from "axios"
import { apiClient } from "./client"
import {
  AgentSignupSchema,
  AuthResponseSchema,
  SessionSchema,
  type AgentSignup,
  type Session,
} from "@/schemas"

export async function getSession(): Promise<Session | null> {
  try {
    const response = await apiClient.get<unknown>("/auth/me")
    return SessionSchema.parse(response.data)
  } catch (error) {
    if (isAxiosError(error) && error.response?.status === 401) return null
    throw error
  }
}

export async function login(
  accountType: "user" | "agent",
  email: string,
  password: string,
) {
  const path = accountType === "agent" ? "/auth/agent/login" : "/auth/login"
  const response = await apiClient.post<unknown>(path, { email, password })
  return AuthResponseSchema.parse(response.data)
}

export async function signupAgent(input: AgentSignup) {
  const parsed = AgentSignupSchema.parse(input)
  const response = await apiClient.post<unknown>("/auth/agent/signup", parsed)
  return AuthResponseSchema.parse(response.data)
}

export async function requestPasswordReset(
  accountType: "user" | "agent",
  email: string,
): Promise<void> {
  await apiClient.post("/auth/forgot-password", {
    account_type: accountType,
    email,
  })
}

export async function resetPassword(
  token: string,
  newPassword: string,
  confirmPassword: string,
): Promise<void> {
  await apiClient.post("/auth/reset-password", {
    token,
    new_password: newPassword,
    confirm_password: confirmPassword,
  })
}

export async function logout(): Promise<void> {
  await apiClient.post("/auth/logout")
}
