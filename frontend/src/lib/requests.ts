import axios, { type AxiosRequestConfig } from "axios"
import camelcaseKeys from "camelcase-keys"
import snakecaseKeys from "snakecase-keys"
import { z } from "zod"

export class ApiError<T = unknown> extends Error {
  public readonly status: number
  public readonly data?: T

  constructor(
    message: string,
    status: number,
    data?: T,
    options?: ErrorOptions,
  ) {
    super(message, options)
    this.name = new.target.name
    this.status = status
    this.data = data
  }
}

export class UnauthorizedError extends ApiError {
  constructor(message = "Unauthorized access", data?: unknown) {
    super(message, axios.HttpStatusCode.Unauthorized, data)
  }
}

export class NetworkError extends ApiError {
  constructor(message = "Network error", cause?: unknown) {
    super(message, 0, undefined, { cause })
  }
}

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api/v1",
  withCredentials: true,
})

api.interceptors.request.use((config) => {
  if (isJsonObject(config.data)) {
    config.data = convertKeys(config.data, (value) => snakecaseKeys(value, { deep: true }))
  }
  if (isJsonObject(config.params)) {
    config.params = convertKeys(config.params, (value) => snakecaseKeys(value, { deep: true }))
  }
  return config
})

api.interceptors.response.use(
  (response) => {
    if (isJsonObject(response.data)) {
      response.data = convertKeys(response.data, (value) => camelcaseKeys(value, { deep: true }))
    }
    return response
  },
  (error: unknown) => Promise.reject(normalizeRequestError(error)),
)

export async function request<T = unknown>(
  config: AxiosRequestConfig,
  responseSchema?: z.ZodType<T>,
): Promise<T> {
  const response = await api<T>(config)
  if (!responseSchema) return response.data

  const parsed = responseSchema.safeParse(response.data)
  if (!parsed.success) {
    throw new ApiError(
      `The server returned an invalid response: ${formatZodIssues(parsed.error)}`,
      response.status,
      parsed.error.issues,
      { cause: parsed.error },
    )
  }
  return parsed.data
}

function isJsonObject(value: unknown): value is Record<string, unknown> | unknown[] {
  if (typeof value !== "object" || value === null) return false
  if (Array.isArray(value)) return true
  const prototype = Object.getPrototypeOf(value)
  return prototype === Object.prototype || prototype === null
}

function convertKeys(
  value: Record<string, unknown> | unknown[],
  convert: (value: Record<string, unknown>) => unknown,
): unknown {
  if (Array.isArray(value)) {
    return value.map((item) => isRecord(item) ? convert(item) : item)
  }
  return convert(value)
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
}

function normalizeRequestError(error: unknown): Error {
  if (!axios.isAxiosError(error)) {
    return error instanceof Error ? error : new Error("An unexpected error occurred.")
  }
  if (!error.response) return new NetworkError(error.message, error)

  const data: unknown = isJsonObject(error.response.data)
    ? convertKeys(error.response.data, (value) => camelcaseKeys(value, { deep: true }))
    : error.response.data
  const message = getApiErrorMessage(data) ?? error.message
  if (error.response.status === axios.HttpStatusCode.Unauthorized) {
    return new UnauthorizedError(message, data)
  }
  return new ApiError(message, error.response.status, data, { cause: error })
}

function getApiErrorMessage(data: unknown): string | undefined {
  if (!data || typeof data !== "object" || !("detail" in data)) return
  const detail = data.detail
  if (typeof detail === "string") return detail
  if (!Array.isArray(detail)) return

  const messages = detail.flatMap((item) => {
    if (!item || typeof item !== "object" || !("msg" in item)) return []
    const path = "loc" in item && Array.isArray(item.loc)
      ? item.loc.filter((part: unknown) => typeof part === "string" || typeof part === "number").join(".")
      : ""
    return [path ? `${path}: ${String(item.msg)}` : String(item.msg)]
  })
  return messages.length ? messages.join("; ") : undefined
}

function formatZodIssues(error: z.ZodError): string {
  return error.issues
    .map((issue) => `${issue.path.join(".") || "response"}: ${issue.message}`)
    .join("; ")
}
