import { createFileRoute } from "@tanstack/react-router"
import { AuthView } from "@/components/AuthView"

export const Route = createFileRoute("/forgot-password")({
  component: () => <AuthView mode="forgot" />,
})
