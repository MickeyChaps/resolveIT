import { z } from "zod"

export const CategorySchema = z.enum(["HARDWARE", "NETWORK", "CYBER"])
export const PrioritySchema = z.enum(["HIGH", "MEDIUM", "LOW"])
export const IssueStatusSchema = z.enum([
  "OPEN",
  "UNASSIGNED",
  "IN_PROGRESS",
  "TESTING",
  "RESOLVED",
  "REOPENED",
])

export const DashboardSummarySchema = z.object({
  total_issues: z.number().nonnegative(),
  resolved: z.number().nonnegative(),
  unassigned: z.number().nonnegative(),
  open: z.number().nonnegative(),
})

export const ActivityPointSchema = z.object({
  month: z.string(),
  created: z.number().nonnegative(),
  resolved: z.number().nonnegative(),
})

export const BreakdownSchema = z.object({
  total: z.number().nonnegative(),
  items: z.array(z.object({ label: z.string(), count: z.number().nonnegative() })),
})

export const DashboardSchema = z.object({
  range: z.enum(["3m", "6m", "12m"]),
  summary: DashboardSummarySchema,
  activity: z.array(ActivityPointSchema),
  by_category: BreakdownSchema,
  by_agent: BreakdownSchema,
})

export const IssueSchema = z.object({
  id: z.number().int().positive(),
  title: z.string(),
  description: z.string().nullable(),
  category: CategorySchema,
  priority: PrioritySchema,
  status: IssueStatusSchema,
  requester_id: z.number().int(),
  assigned_agent_id: z.number().int().nullable(),
  date_created: z.string(),
  date_updated: z.string().nullable(),
  resolved_date: z.string().nullable(),
  requester_name: z.string().optional(),
  assigned_agent_name: z.string().nullable().optional(),
})
export const IssuesSchema = z.array(IssueSchema)

export const CreateIssueSchema = z.object({
  title: z.string().trim().min(3, "Enter at least 3 characters."),
  description: z.string().trim().min(5, "Enter at least 5 characters."),
  category: CategorySchema,
  priority: PrioritySchema,
})

export const AgentSchema = z.object({
  id: z.number().int().positive(),
  first_name: z.string(),
  last_name: z.string(),
  email: z.string().email(),
  department_id: z.number().int().nullable(),
  role: z.enum(["JUNIOR_AGENT", "SENIOR_AGENT"]),
  is_active: z.boolean(),
  date_created: z.string(),
  date_updated: z.string().nullable(),
  specialty: z.string().optional(),
  assigned_issues: z.number().nonnegative().optional(),
})
export const AgentsSchema = z.array(AgentSchema)

export const CreateAgentSchema = z.object({
  first_name: z.string().trim().min(1, "Enter a first name."),
  last_name: z.string().trim().min(1, "Enter a last name."),
  email: z.string().trim().email("Enter a valid email address."),
  password: z.string().min(8, "Use at least 8 characters."),
  is_active: z.boolean(),
})

export const UserSchema = z.object({
  id: z.number().int().positive(),
  first_name: z.string(),
  last_name: z.string(),
  email: z.string().email(),
  department_id: z.number().int().nullable(),
  is_active: z.boolean(),
  date_created: z.string(),
  date_updated: z.string().nullable(),
})

export const SessionSchema = z.discriminatedUnion("actor_type", [
  z.object({
    actor_type: z.literal("user"),
    user: UserSchema,
    agent: z.null().optional(),
  }),
  z.object({
    actor_type: z.literal("agent"),
    agent: AgentSchema,
    user: z.null().optional(),
  }),
])

const AuthTokenSchema = z.object({
  access_token: z.string(),
  token_type: z.string(),
})

export const AuthResponseSchema = z.union([
  AuthTokenSchema.extend({ user: UserSchema }),
  AuthTokenSchema.extend({ agent: AgentSchema }),
])

export const AgentSignupSchema = z.object({
  first_name: z.string().trim().min(1, "Enter your first name."),
  last_name: z.string().trim().min(1, "Enter your last name."),
  email: z.string().trim().email("Enter a valid email address."),
  password: z.string().min(8, "Use at least 8 characters."),
})

export const FileSchema = z.object({
  id: z.string(),
  name: z.string(),
  type: z.enum(["PDF", "CSV", "XLSX"]),
  date_exported: z.string(),
  size: z.string(),
  exported_by: z.string(),
  download_url: z.string().optional(),
  is_personal: z.boolean().optional(),
})
export const FilesSchema = z.array(FileSchema)

export const ReportResponseSchema = z.object({
  start_date: z.string().nullable(),
  end_date: z.string().nullable(),
  summary: z.object({
    total_tickets: z.number(),
    open_tickets: z.number(),
    resolved_tickets: z.number(),
    unassigned_tickets: z.number(),
  }),
  by_status: z.array(z.object({ label: z.string(), count: z.number() })),
  by_category: z.array(z.object({ label: z.string(), count: z.number() })),
  by_agent: z.array(z.object({ label: z.string(), count: z.number() })),
  tickets: z.array(
    z.object({
      id: z.number(),
      title: z.string(),
      status: z.string(),
      category: z.string(),
      priority: z.string(),
      requester_name: z.string(),
      assigned_agent_name: z.string().nullable(),
      date_created: z.string(),
      date_updated: z.string().nullable(),
      resolved_date: z.string().nullable(),
    }),
  ),
})

export type Dashboard = z.infer<typeof DashboardSchema>
export type Issue = z.infer<typeof IssueSchema>
export type CreateIssue = z.infer<typeof CreateIssueSchema>
export type Agent = z.infer<typeof AgentSchema>
export type CreateAgent = z.infer<typeof CreateAgentSchema>
export type User = z.infer<typeof UserSchema>
export type Session = z.infer<typeof SessionSchema>
export type AuthResponse = z.infer<typeof AuthResponseSchema>
export type AgentSignup = z.infer<typeof AgentSignupSchema>
export type FileRecord = z.infer<typeof FileSchema>
