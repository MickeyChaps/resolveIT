import type { ZodType } from "zod"
import { request } from "@/lib/requests"

export const isMockMode = import.meta.env.VITE_USE_MOCKS === "true"

export async function getValidated<T>(
  path: string,
  schema: ZodType<T>,
  fallback: T,
): Promise<T> {
  if (isMockMode) return schema.parse(fallback)
  return request({ method: "GET", url: path }, schema)
}
