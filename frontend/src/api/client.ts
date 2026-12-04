import axios from "axios"
import type { ZodType } from "zod"

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api/v1",
  headers: { "Content-Type": "application/json" },
  withCredentials: true,
})

export const isMockMode = import.meta.env.VITE_USE_MOCKS === "true"

export async function getValidated<T>(
  path: string,
  schema: ZodType<T>,
  fallback: T,
): Promise<T> {
  if (isMockMode) return schema.parse(fallback)
  const response = await apiClient.get<unknown>(path)
  return schema.parse(response.data)
}
