import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import {
  getSession,
  login,
  logout,
  requestPasswordReset,
  resetPassword,
  signupUser,
} from "@/api/auth"
import { createAgent, getAgents } from "@/api/agents"
import { getDashboard } from "@/api/dashboard"
import { downloadFile, getFiles } from "@/api/files"
import { assignIssue, claimIssue, createIssue, getIssues, updateIssueStatus } from "@/api/issues"
import { mockAgents, mockIssues } from "@/api/mockData"
import type { AuthResponse, CreateAgent, CreateIssue, FileRecord, Issue, Session, UserSignup } from "@/schemas"

export const queryKeys = {
  session: ["session"] as const,
  dashboard: ["dashboard"] as const,
  issues: ["issues"] as const,
  agents: ["agents"] as const,
  files: (mine: boolean) => ["files", mine] as const,
}

export function useSessionQuery(enabled = true) {
  return useQuery({
    queryKey: queryKeys.session,
    queryFn: getSession,
    enabled,
    retry: false,
  })
}

export function useLoginMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { accountType: "user" | "agent"; email: string; password: string }) =>
      login(input.accountType, input.email, input.password),
    onSuccess: (authResponse) => {
      queryClient.setQueryData(queryKeys.session, sessionFromAuthResponse(authResponse))
    },
  })
}

export function useUserSignupMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: UserSignup) => signupUser(input),
    onSuccess: (authResponse) => {
      queryClient.setQueryData(queryKeys.session, sessionFromAuthResponse(authResponse))
    },
  })
}

function sessionFromAuthResponse(authResponse: AuthResponse): Session {
  if ("user" in authResponse) {
    return { actorType: "user", user: authResponse.user }
  }
  return { actorType: "agent", agent: authResponse.agent }
}

export function useForgotPasswordMutation() {
  return useMutation({
    mutationFn: (input: { accountType: "user" | "agent"; email: string }) =>
      requestPasswordReset(input.accountType, input.email),
  })
}

export function useResetPasswordMutation() {
  return useMutation({
    mutationFn: (input: { token: string; password: string; confirmPassword: string }) =>
      resetPassword(input.token, input.password, input.confirmPassword),
  })
}

export function useLogoutMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: logout,
    onSuccess: () => queryClient.clear(),
  })
}

export function useDashboardQuery(enabled = true) {
  return useQuery({ queryKey: queryKeys.dashboard, queryFn: getDashboard, enabled })
}

export function useIssuesQuery(enabled = true, refetchInterval: number | false = false) {
  return useQuery({
    queryKey: queryKeys.issues,
    queryFn: getIssues,
    enabled,
    refetchInterval,
  })
}

export function useAgentsQuery(enabled = true) {
  return useQuery({ queryKey: queryKeys.agents, queryFn: getAgents, enabled })
}

export function useFilesQuery(mine = false) {
  return useQuery({
    queryKey: queryKeys.files(mine),
    queryFn: () => getFiles(mine),
  })
}

export function useDownloadFileMutation() {
  return useMutation({ mutationFn: (file: FileRecord) => downloadFile(file) })
}

export function useCreateIssueMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateIssue) => createIssue(input),
    onSuccess: async (created) => {
      queryClient.setQueryData(
        queryKeys.issues,
        (existing: Awaited<ReturnType<typeof getIssues>> | undefined) => [
          created,
          ...(existing ?? mockIssues).filter((issue) => issue.id !== created.id),
        ],
      )
      await queryClient.invalidateQueries({ queryKey: queryKeys.issues })
      await queryClient.invalidateQueries({ queryKey: queryKeys.dashboard })
    },
  })
}

export function useUpdateIssueStatusMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { issueId: number; status: Issue["status"] }) =>
      updateIssueStatus(input.issueId, input.status),
    onSuccess: async (updated) => {
      queryClient.setQueryData(
        queryKeys.issues,
        (existing: Awaited<ReturnType<typeof getIssues>> | undefined) =>
          existing?.map((issue) => issue.id === updated.id ? updated : issue),
      )
      await queryClient.invalidateQueries({ queryKey: queryKeys.issues })
      await queryClient.invalidateQueries({ queryKey: queryKeys.dashboard })
      await queryClient.invalidateQueries({ queryKey: ["files"] })
    },
  })
}

export function useAssignIssueMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { issueId: number; assignedAgentId: number }) =>
      assignIssue(input.issueId, input.assignedAgentId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.issues })
      await queryClient.invalidateQueries({ queryKey: queryKeys.dashboard })
    },
  })
}

export function useClaimIssueMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { issueId: number; agentId: number }) =>
      claimIssue(input.issueId, input.agentId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.issues })
      await queryClient.invalidateQueries({ queryKey: queryKeys.dashboard })
    },
  })
}

export function useCreateAgentMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CreateAgent) => createAgent(input),
    onSuccess: async (created) => {
      queryClient.setQueryData(
        queryKeys.agents,
        (existing: Awaited<ReturnType<typeof getAgents>> | undefined) => [
          created,
          ...(existing ?? mockAgents).filter((agent) => agent.id !== created.id),
        ],
      )
      await queryClient.invalidateQueries({ queryKey: queryKeys.agents })
    },
  })
}
