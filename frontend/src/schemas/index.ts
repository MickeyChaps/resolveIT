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
  totalIssues: z.number().nonnegative(),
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
  byCategory: BreakdownSchema,
  byAgent: BreakdownSchema,
})

export const IssueSchema = z.object({
  id: z.number().int().positive(),
  title: z.string(),
  description: z.string().nullable(),
  category: CategorySchema,
  priority: PrioritySchema,
  status: IssueStatusSchema,
  requesterId: z.number().int(),
  assignedAgentId: z.number().int().nullable(),
  dateCreated: z.string(),
  dateUpdated: z.string().nullable(),
  resolvedDate: z.string().nullable(),
  requesterName: z.string().optional(),
  assignedAgentName: z.string().nullable().optional(),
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
  firstName: z.string(),
  lastName: z.string(),
  email: z.string().email(),
  departmentId: z.number().int().nullable(),
  role: z.enum(["JUNIOR_AGENT", "SENIOR_AGENT"]),
  isActive: z.boolean(),
  dateCreated: z.string(),
  dateUpdated: z.string().nullable(),
  specialty: z.string().optional(),
  assignedIssues: z.number().nonnegative().optional(),
})
export const AgentsSchema = z.array(AgentSchema)

export const CreateAgentSchema = z.object({
  firstName: z.string().trim().min(1, "Enter a first name."),
  lastName: z.string().trim().min(1, "Enter a last name."),
  email: z.string().trim().email("Enter a valid email address."),
  password: z.string().min(8, "Use at least 8 characters."),
  isActive: z.boolean(),
})

export const UserSchema = z.object({
  id: z.number().int().positive(),
  firstName: z.string(),
  lastName: z.string(),
  email: z.string().email(),
  departmentId: z.number().int().nullable(),
  isActive: z.boolean(),
  dateCreated: z.string(),
  dateUpdated: z.string().nullable(),
})

export const SessionSchema = z.discriminatedUnion("actorType", [
  z.object({
    actorType: z.literal("user"),
    user: UserSchema,
    agent: z.null().optional(),
  }),
  z.object({
    actorType: z.literal("agent"),
    agent: AgentSchema,
    user: z.null().optional(),
  }),
])

const AuthTokenSchema = z.object({
  accessToken: z.string(),
  tokenType: z.string(),
})

export const AuthResponseSchema = z.union([
  AuthTokenSchema.extend({ user: UserSchema }),
  AuthTokenSchema.extend({ agent: AgentSchema }),
])

export const UserSignupSchema = z.object({
  firstName: z.string().trim().min(1, "Enter your first name."),
  lastName: z.string().trim().min(1, "Enter your last name."),
  email: z.string().trim().email("Enter a valid email address."),
  password: z.string().min(8, "Use at least 8 characters."),
})

export const FileSchema = z.object({
  id: z.string(),
  name: z.string(),
  type: z.enum(["PDF", "CSV", "XLSX"]),
  dateExported: z.string(),
  size: z.string(),
  exportedBy: z.string(),
  downloadUrl: z.string().optional(),
  isPersonal: z.boolean().optional(),
})
export const FilesSchema = z.array(FileSchema)

export const ReportResponseSchema = z.object({
  startDate: z.string().nullable(),
  endDate: z.string().nullable(),
  summary: z.object({
    totalTickets: z.number(),
    openTickets: z.number(),
    resolvedTickets: z.number(),
    unassignedTickets: z.number(),
  }),
  byStatus: z.array(z.object({ label: z.string(), count: z.number() })),
  byCategory: z.array(z.object({ label: z.string(), count: z.number() })),
  byAgent: z.array(z.object({ label: z.string(), count: z.number() })),
  tickets: z.array(
    z.object({
      id: z.number(),
      title: z.string(),
      status: z.string(),
      category: z.string(),
      priority: z.string(),
      requesterName: z.string(),
      assignedAgentName: z.string().nullable(),
      dateCreated: z.string(),
      dateUpdated: z.string().nullable(),
      resolvedDate: z.string().nullable(),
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
export type UserSignup = z.infer<typeof UserSignupSchema>
export type FileRecord = z.infer<typeof FileSchema>
