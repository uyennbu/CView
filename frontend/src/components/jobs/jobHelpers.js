export const CARD_PASTELS = [
  'bg-[#f1edfc]',
  'bg-[#e8fbf7]',
  'bg-[#fff1dc]',
  'bg-[#edf5fd]',
  'bg-[#f9effb]',
  'bg-[#fff3d8]',
]

export const POPULAR_SEARCHES = [
  'UI/UX Designer',
  'Product Designer',
  'Marketing',
  'Frontend Developer',
]

export const EXPERIENCE_OPTIONS = [
  { value: 'none', label: 'Chưa có kinh nghiệm' },
  { value: 'under1', label: 'Dưới 1 năm' },
  { value: '1to3', label: '1–3 năm' },
  { value: '3to5', label: '3–5 năm' },
  { value: 'over5', label: 'Trên 5 năm' },
]

export const WORK_MODE_OPTIONS = [
  { value: 'ON_SITE', label: 'Tại văn phòng' },
  { value: 'HYBRID', label: 'Hybrid' },
  { value: 'REMOTE', label: 'Từ xa' },
]

export const EMPLOYMENT_OPTIONS = [
  { value: 'FULL_TIME', label: 'Toàn thời gian' },
  { value: 'PART_TIME', label: 'Bán thời gian' },
  { value: 'FREELANCE', label: 'Freelance' },
  { value: 'INTERNSHIP', label: 'Thực tập sinh' },
]

export const SALARY_OPTIONS = [
  { value: '', label: 'Tất cả mức lương' },
  { value: 'under10', label: 'Dưới 10 triệu' },
  { value: '10to15', label: '10 – 15 triệu' },
  { value: '15to20', label: '15 – 20 triệu' },
  { value: 'over20', label: '20 – 35 triệu' },
]

export function formatWorkModeLabel(mode) {
  if (mode === 'ON_SITE') return 'Tại văn phòng'
  if (mode === 'REMOTE') return 'Từ xa'
  if (mode === 'HYBRID') return 'Hybrid'
  return mode || 'Tại văn phòng'
}

export function formatEmploymentLabel(type) {
  if (type === 'FULL_TIME') return 'Toàn thời gian'
  if (type === 'PART_TIME') return 'Bán thời gian'
  if (type === 'INTERNSHIP') return 'Thực tập'
  if (type === 'FREELANCE') return 'Freelance'
  if (type === 'CONTRACT') return 'Hợp đồng'
  return type || 'Toàn thời gian'
}

export function formatExperienceLabel(years) {
  const num = Number(years || 0)
  if (num <= 0) return 'Không yêu cầu KN'
  if (num < 1) return 'Dưới 1 năm kinh nghiệm'
  return `${num} năm kinh nghiệm`
}

export function formatPostedAgo(createdAt) {
  if (!createdAt) return 'Mới đăng'
  const created = new Date(createdAt)
  if (Number.isNaN(created.getTime())) return 'Mới đăng'
  const diffMs = Date.now() - created.getTime()
  const diffHours = Math.max(1, Math.floor(diffMs / (1000 * 60 * 60)))
  if (diffHours < 24) return `Đăng ${diffHours} giờ trước`
  const diffDays = Math.floor(diffHours / 24)
  if (diffDays <= 30) return `Đăng ${diffDays} ngày trước`
  return `Đăng ${created.toLocaleDateString('vi-VN')}`
}

export function formatRemainingDeadline(deadline) {
  if (!deadline) return 'Đang mở ứng tuyển'
  const end = new Date(deadline)
  if (Number.isNaN(end.getTime())) return 'Đang mở ứng tuyển'
  const diffDays = Math.ceil((end.getTime() - Date.now()) / (1000 * 60 * 60 * 24))
  if (diffDays > 0) return `Còn ${diffDays} ngày ứng tuyển`
  return `Hạn nộp: ${end.toLocaleDateString('vi-VN')}`
}

export function matchesExperienceFilter(years, expFilter) {
  if (!expFilter) return true
  const num = Number(years || 0)
  if (expFilter === 'none') return num <= 0
  if (expFilter === 'under1') return num > 0 && num < 1
  if (expFilter === '1to3') return num >= 1 && num <= 3
  if (expFilter === '3to5') return num > 3 && num <= 5
  if (expFilter === 'over5') return num > 5
  return true
}

export function mapJobSearchItem(item, idx) {
  const salaryText = item.is_salary_negotiable
    ? 'Thỏa thuận'
    : item.salary_min && item.salary_max
      ? `${(item.salary_min / 1000000).toFixed(0)}–${(item.salary_max / 1000000).toFixed(0)} triệu / tháng`
      : item.salary_min
        ? `Từ ${(item.salary_min / 1000000).toFixed(0)} triệu / tháng`
        : 'Thỏa thuận'

  const splitLines = (text) =>
    typeof text === 'string'
      ? text
          .split('\n')
          .map((s) => s.trim().replace(/^[-*•]\s*/, ''))
          .filter(Boolean)
      : Array.isArray(text)
        ? text
        : []

  return {
    id: item.job_id,
    title: item.title,
    position: item.position,
    company: item.company_name || 'Doanh nghiệp CView',
    panelBg: CARD_PASTELS[idx % CARD_PASTELS.length],
    featured: idx === 0,
    city: item.address?.city || 'Toàn quốc',
    employmentType: item.job_type,
    workMode: item.workplace_type,
    experienceYearsMin: item.experience_years_min,
    experienceText: formatExperienceLabel(item.experience_years_min),
    salary: item.salary_min || 0,
    salaryText,
    postedAgo: formatPostedAgo(item.created_at),
    remainingText: formatRemainingDeadline(item.deadline),
    tags: (item.skills || []).map((s) => s.skill_name),
    description: item.job_description,
    requirements: splitLines(item.requirements),
    benefits: splitLines(item.benefits),
    deadline: item.deadline
      ? new Date(item.deadline).toLocaleDateString('vi-VN')
      : 'Không giới hạn',
  }
}

export function buildAppliedChips(filters, domains, updateFilter) {
  const chips = []
  if (filters.domain_id) {
    const dom = domains.find((d) => String(d.domain_id) === String(filters.domain_id))
    chips.push({
      key: 'domain_id',
      label: dom ? dom.domain_name : `Lĩnh vực #${filters.domain_id}`,
      onRemove: () => updateFilter('domain_id', ''),
    })
  }
  if (filters.city) {
    chips.push({
      key: 'city',
      label: filters.city,
      onRemove: () => updateFilter('city', ''),
    })
  }
  if (filters.salary) {
    const sal = SALARY_OPTIONS.find((s) => s.value === filters.salary)
    if (sal) {
      chips.push({
        key: 'salary',
        label: sal.label,
        onRemove: () => updateFilter('salary', ''),
      })
    }
  }
  if (filters.experience) {
    const exp = EXPERIENCE_OPTIONS.find((e) => e.value === filters.experience)
    if (exp) {
      chips.push({
        key: 'experience',
        label: exp.label,
        onRemove: () => updateFilter('experience', ''),
      })
    }
  }
  if (filters.workMode) {
    const wm = WORK_MODE_OPTIONS.find((w) => w.value === filters.workMode)
    if (wm) {
      chips.push({
        key: 'workMode',
        label: wm.label,
        onRemove: () => updateFilter('workMode', ''),
      })
    }
  }
  if (filters.employmentType) {
    const emp = EMPLOYMENT_OPTIONS.find((e) => e.value === filters.employmentType)
    if (emp) {
      chips.push({
        key: 'employmentType',
        label: emp.label,
        onRemove: () => updateFilter('employmentType', ''),
      })
    }
  }
  if (filters.keyword.trim()) {
    chips.push({
      key: 'keyword',
      label: filters.keyword.trim(),
      onRemove: () => updateFilter('keyword', ''),
    })
  }
  return chips
}
