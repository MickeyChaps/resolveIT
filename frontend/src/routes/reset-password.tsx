import { createFileRoute } from "@tanstack/react-router"
import { AuthView } from "@/components/AuthView"

export const Route = createFileRoute("/reset-password")({
  component: () => <AuthView mode="reset" />,
})
