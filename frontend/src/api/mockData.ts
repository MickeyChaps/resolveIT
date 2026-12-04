import type { Agent, Dashboard, FileRecord, Issue } from "@/schemas"

const now = new Date()
const date = (offset: number) => new Date(now.getTime() - offset * 86_400_000).toISOString()

export const mockDashboard: Dashboard = {
  range: "6m",
  summary: { total_issues: 4263, resolved: 3263, unassigned: 350, open: 1000 },
  activity: [
    { month: "Jul", created: 1, resolved: 0 },
    { month: "Aug", created: 1, resolved: 0 },
    { month: "Sep", created: 0, resolved: 0 },
    { month: "Oct", created: 1, resolved: 0 },
    { month: "Nov", created: 1, resolved: 1 },
    { month: "Dec", created: 2, resolved: 1 },
  ],
  by_category: {
    total: 6,
    items: [
      { label: "Network", count: 3 },
      { label: "Laptops", count: 2 },
      { label: "Cyber", count: 1 },
    ],
  },
  by_agent: {
    total: 12,
    items: [
      { label: "Maxceen", count: 4 },
      { label: "George", count: 3 },
      { label: "Sharon", count: 5 },
    ],
  },
}

export const mockAgents: Agent[] = [
  {
    id: 1, first_name: "George", last_name: "Moyo", email: "george.moyo@helpdesk.co",
    department_id: 1, role: "SENIOR_AGENT", is_active: true, date_created: date(360),
    date_updated: null, specialty: "Network", assigned_issues: 7,
  },
  {
    id: 2, first_name: "Maxceen", last_name: "Dube", email: "maxceen.dube@helpdesk.co",
    department_id: 2, role: "JUNIOR_AGENT", is_active: true, date_created: date(300),
    date_updated: null, specialty: "Laptops", assigned_issues: 6,
  },
  {
    id: 3, first_name: "Sharon", last_name: "Banda", email: "sharon.banda@helpdesk.co",
    department_id: 3, role: "JUNIOR_AGENT", is_active: true, date_created: date(250),
    date_updated: null, specialty: "Cyber", assigned_issues: 5,
  },
  {
    id: 4, first_name: "Tendai", last_name: "Ncube", email: "tendai.ncube@helpdesk.co",
    department_id: 1, role: "JUNIOR_AGENT", is_active: false, date_created: date(200),
    date_updated: null, specialty: "Network", assigned_issues: 0,
  },
]

export const mockIssues: Issue[] = [
  {
    id: 4263, title: "VPN connection fails", description: "Cannot connect to the company VPN.",
    category: "NETWORK", priority: "HIGH", status: "OPEN", requester_id: 1,
    assigned_agent_id: 1, date_created: date(0), date_updated: null, resolved_date: null,
    requester_name: "A. Moyo", assigned_agent_name: "George",
  },
  {
    id: 4262, title: "Laptop will not start", description: "Laptop powers off before startup.",
    category: "HARDWARE", priority: "HIGH", status: "IN_PROGRESS", requester_id: 1,
    assigned_agent_id: 2, date_created: date(0), date_updated: null, resolved_date: null,
    requester_name: "T. Dube", assigned_agent_name: "Maxceen",
  },
  {
    id: 4261, title: "Suspicious email received", description: "Potential phishing email received.",
    category: "CYBER", priority: "HIGH", status: "UNASSIGNED", requester_id: 1,
    assigned_agent_id: null, date_created: date(1), date_updated: null, resolved_date: null,
    requester_name: "N. Ncube", assigned_agent_name: null,
  },
  {
    id: 4260, title: "Email access restored", description: "Outlook credentials reset.",
    category: "NETWORK", priority: "MEDIUM", status: "RESOLVED", requester_id: 1,
    assigned_agent_id: 3, date_created: date(2), date_updated: date(1), resolved_date: date(1),
    requester_name: "S. Banda", assigned_agent_name: "Sharon",
  },
  {
    id: 4259, title: "Printer not responding", description: "The shared office printer is offline.",
    category: "HARDWARE", priority: "LOW", status: "OPEN", requester_id: 1,
    assigned_agent_id: 2, date_created: date(3), date_updated: null, resolved_date: null,
    requester_name: "R. Maseko", assigned_agent_name: "Maxceen",
  },
  {
    id: 4258, title: "Wi-Fi drops frequently", description: "Connection disconnects several times a day.",
    category: "NETWORK", priority: "MEDIUM", status: "IN_PROGRESS", requester_id: 1,
    assigned_agent_id: 1, date_created: date(4), date_updated: null, resolved_date: null,
    requester_name: "P. Ndlovu", assigned_agent_name: "George",
  },
]

export const mockFiles: FileRecord[] = [
  {
    id: "file-1", name: "All issues · November 2026.pdf", type: "PDF",
    date_exported: "02 Dec 2026 · 09:45", size: "1.2 MB", exported_by: "Michael Chapisa", is_personal: false,
  },
  {
    id: "file-2", name: "Network issues · November.csv", type: "CSV",
    date_exported: "01 Dec 2026 · 16:20", size: "84 KB", exported_by: "George Moyo", is_personal: false,
  },
  {
    id: "file-3", name: "Team performance · November.xlsx", type: "XLSX",
    date_exported: "01 Dec 2026 · 14:05", size: "246 KB", exported_by: "Sharon Banda", is_personal: false,
  },
  {
    id: "file-4", name: "My issues · November 2026.pdf", type: "PDF",
    date_exported: "30 Nov 2026 · 11:10", size: "640 KB", exported_by: "Michael Chapisa", is_personal: true,
  },
  {
    id: "file-5", name: "My open issues · November.csv", type: "CSV",
    date_exported: "29 Nov 2026 · 08:30", size: "42 KB", exported_by: "Michael Chapisa", is_personal: true,
  },
  {
    id: "file-6", name: "My issue history · October.xlsx", type: "XLSX",
    date_exported: "01 Nov 2026 · 10:15", size: "128 KB", exported_by: "Michael Chapisa", is_personal: true,
  },
]
