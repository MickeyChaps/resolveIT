import { getValidated } from "./client"
import { mockDashboard } from "./mockData"
import { DashboardSchema } from "@/schemas"

export function getDashboard() {
  return getValidated("/dashboard/overview?range=6m", DashboardSchema, mockDashboard)
}
