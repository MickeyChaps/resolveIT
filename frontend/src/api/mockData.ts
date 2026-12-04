import type { Agent, Dashboard, FileRecord, Issue } from "@/schemas"

const now = new Date()
const date = (offset: number) => new Date(now.getTime() - offset * 86_400_000).toISOString()

export const mockDashboard: Dashboard = {
  range: "6m",
  summary: { totalIssues: 4263, resolved: 3263, unassigned: 350, open: 1000 },
  activity: [
    { month: "Jul", created: 1, resolved: 0 },
    { month: "Aug", created: 1, resolved: 0 },
    { month: "Sep", created: 0, resolved: 0 },
    { month: "Oct", created: 1, resolved: 0 },
    { month: "Nov", created: 1, resolved: 1 },
    { month: "Dec", created: 2, resolved: 1 },
  ],
  byCategory: {
    total: 6,
    items: [
      { label: "Network", count: 3 },
      { label: "Laptops", count: 2 },
      { label: "Cyber", count: 1 },
    ],
  },
  byAgent: {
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
    id: 1, firstName: "George", lastName: "Moyo", email: "george.moyo@helpdesk.co",
    departmentId: 1, role: "SENIOR_AGENT", isActive: true, dateCreated: date(360),
    dateUpdated: null, specialty: "Network", assignedIssues: 7,
  },
  {
    id: 2, firstName: "Maxceen", lastName: "Dube", email: "maxceen.dube@helpdesk.co",
    departmentId: 2, role: "JUNIOR_AGENT", isActive: true, dateCreated: date(300),
    dateUpdated: null, specialty: "Laptops", assignedIssues: 6,
  },
  {
    id: 3, firstName: "Sharon", lastName: "Banda", email: "sharon.banda@helpdesk.co",
    departmentId: 3, role: "JUNIOR_AGENT", isActive: true, dateCreated: date(250),
    dateUpdated: null, specialty: "Cyber", assignedIssues: 5,
  },
  {
    id: 4, firstName: "Tendai", lastName: "Ncube", email: "tendai.ncube@helpdesk.co",
    departmentId: 1, role: "JUNIOR_AGENT", isActive: false, dateCreated: date(200),
    dateUpdated: null, specialty: "Network", assignedIssues: 0,
  },
]

export const mockIssues: Issue[] = [
  {
    id: 4263, title: "VPN connection fails", description: "Cannot connect to the company VPN.",
    category: "NETWORK", priority: "HIGH", status: "OPEN", requesterId: 1,
    assignedAgentId: 1, dateCreated: date(0), dateUpdated: null, resolvedDate: null,
    requesterName: "A. Moyo", assignedAgentName: "George",
  },
  {
    id: 4262, title: "Laptop will not start", description: "Laptop powers off before startup.",
    category: "HARDWARE", priority: "HIGH", status: "IN_PROGRESS", requesterId: 1,
    assignedAgentId: 2, dateCreated: date(0), dateUpdated: null, resolvedDate: null,
    requesterName: "T. Dube", assignedAgentName: "Maxceen",
  },
  {
    id: 4261, title: "Suspicious email received", description: "Potential phishing email received.",
    category: "CYBER", priority: "HIGH", status: "UNASSIGNED", requesterId: 1,
    assignedAgentId: null, dateCreated: date(1), dateUpdated: null, resolvedDate: null,
    requesterName: "N. Ncube", assignedAgentName: null,
  },
  {
    id: 4260, title: "Email access restored", description: "Outlook credentials reset.",
    category: "NETWORK", priority: "MEDIUM", status: "RESOLVED", requesterId: 1,
    assignedAgentId: 3, dateCreated: date(2), dateUpdated: date(1), resolvedDate: date(1),
    requesterName: "S. Banda", assignedAgentName: "Sharon",
  },
  {
    id: 4259, title: "Printer not responding", description: "The shared office printer is offline.",
    category: "HARDWARE", priority: "LOW", status: "OPEN", requesterId: 1,
    assignedAgentId: 2, dateCreated: date(3), dateUpdated: null, resolvedDate: null,
    requesterName: "R. Maseko", assignedAgentName: "Maxceen",
  },
  {
    id: 4258, title: "Wi-Fi drops frequently", description: "Connection disconnects several times a day.",
    category: "NETWORK", priority: "MEDIUM", status: "IN_PROGRESS", requesterId: 1,
    assignedAgentId: 1, dateCreated: date(4), dateUpdated: null, resolvedDate: null,
    requesterName: "P. Ndlovu", assignedAgentName: "George",
  },
]

export const mockFiles: FileRecord[] = [
  {
    id: "file-1", name: "All issues · November 2026.pdf", type: "PDF",
    dateExported: "02 Dec 2026 · 09:45", size: "1.2 MB", exportedBy: "Michael Chapisa", isPersonal: false,
  },
  {
    id: "file-2", name: "Network issues · November.csv", type: "CSV",
    dateExported: "01 Dec 2026 · 16:20", size: "84 KB", exportedBy: "George Moyo", isPersonal: false,
  },
  {
    id: "file-3", name: "Team performance · November.xlsx", type: "XLSX",
    dateExported: "01 Dec 2026 · 14:05", size: "246 KB", exportedBy: "Sharon Banda", isPersonal: false,
  },
  {
    id: "file-4", name: "My issues · November 2026.pdf", type: "PDF",
    dateExported: "30 Nov 2026 · 11:10", size: "640 KB", exportedBy: "Michael Chapisa", isPersonal: true,
  },
  {
    id: "file-5", name: "My open issues · November.csv", type: "CSV",
    dateExported: "29 Nov 2026 · 08:30", size: "42 KB", exportedBy: "Michael Chapisa", isPersonal: true,
  },
  {
    id: "file-6", name: "My issue history · October.xlsx", type: "XLSX",
    dateExported: "01 Nov 2026 · 10:15", size: "128 KB", exportedBy: "Michael Chapisa", isPersonal: true,
  },
]
