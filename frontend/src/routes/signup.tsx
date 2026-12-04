import { createFileRoute } from "@tanstack/react-router"
import { AuthView } from "@/components/AuthView"

export const Route = createFileRoute("/signup")({
  component: () => <AuthView mode="signup" />,
})
