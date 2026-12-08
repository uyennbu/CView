// Dữ liệu mẫu dùng tạm khi chưa nối API Backend
export const mockDashboardData = {
  header: {
    lastUpdated: "25/11/2026 - 10:30 (UTC+7)",
    pendingSlaCount: 12,
  },
  statCards: {
    pendingJobs: { total: 48, overdue24h: 12 },
    usersAndRecruiters: { total: 24860, candidates: 22374, recruiters: 2486 },
    cvAnalyses: { total30Days: 18420, totalPairs: 268400, avgMatchingScore: 72.4 },
    systemHealth: { avgResponseMs: 184, criticalErrorsCount: 3 },
  },
  priorityQueue: [
    { id: "FJ-1048", position: "Backend Engineer", company: "Nếp Commerce", verified: true, salary: "32–45 triệu", timeSent: "24/11 · 07:10", slaText: "27g 20p · Quá SLA", isOverdue: true },
    { id: "FJ-1046", position: "Data Analyst", company: "Lá Digital", verified: true, salary: "25–35 triệu", timeSent: "23/11 · 16:20", slaText: "42g 10p · Quá SLA", isOverdue: true },
    { id: "FJ-031", position: "UI/UX Designer", company: "Mây Studio", verified: false, salary: "25–35 triệu", timeSent: "24/11 · 15:00", slaText: "19g 30p", isOverdue: false },
    { id: "FJ-032", position: "Content Marketing", company: "Mây Studio", verified: false, salary: "15–22 triệu", timeSent: "25/11 · 08:10", slaText: "2g 20p", isOverdue: false },
  ],
  matchingQuality: {
    avgScore: 72.4,
    categories: [
      { label: "< 50 · Kém", percent: 18, color: "bg-red-200" },
      { label: "50–< 70 · Trung bình", percent: 26, color: "bg-amber-200" },
      { label: "70–85 · Khá", percent: 38, color: "bg-indigo-300" },
      { label: "> 85 · Rất phù hợp", percent: 18, color: "bg-emerald-800" },
    ],
  },
  skillGaps: [
    { skill: "React", requiredJobs: 820, gapPercent: 42 },
    { skill: "SQL", requiredJobs: 760, gapPercent: 38 },
    { skill: "Figma", requiredJobs: 640, gapPercent: 27 },
    { skill: "Tiếng Anh", requiredJobs: 590, gapPercent: 46 },
    { skill: "Python", requiredJobs: 520, gapPercent: 35 },
  ],
  suspiciousLogins: [
    { ip: "198.51.100.24", failedCount: 64 },
    { ip: "203.0.113.18", failedCount: 38 },
    { ip: "192.0.2.42", failedCount: 27 },
  ],
  criticalIncidents: [
    { time: "10:24", service: "MATCHING_ENGINE", code: "MATCH_TIMEOUT" },
    { time: "10:19", service: "CV_PARSER", code: "CV_PARSE_FAILED" },
    { time: "10:14", service: "AUTH_SERVICE", code: "RATE_LIMIT_WARN" },
  ],
};