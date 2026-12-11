
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  getMyCandidateProfile,
  getMySavedJobs,
  updateMyCandidateProfile,
} from '../services/candidateService'
import { listMyAnalyses } from '../services/resumeService'

const tabs = [
  { id: 'overview', label: 'Tổng quan' },
  { id: 'saved', label: 'Việc làm đã lưu' },
  { id: 'settings', label: 'Cài đặt' },
]

function getInitials(name = '') {
  return name
    .trim()
    .split(/\s+/)
    .slice(-2)
    .map((word) => word[0])
    .join('')
    .toUpperCase() || 'U'
}

function Icon({ name, className = 'h-5 w-5' }) {
  const paths = {
    overview: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
    bookmark: <path d="M6 4.5A1.5 1.5 0 0 1 7.5 3h9A1.5 1.5 0 0 1 18 4.5V21l-6-4-6 4z" />,
    settings: <><circle cx="12" cy="12" r="3" /><path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.7a8 8 0 0 1-1.5.9l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.5-.9l-1.7.7-1.4-2.4 1.4-1.1a7 7 0 0 1 0-1.8l-1.4-1.1 1.4-2.4 1.7.7a8 8 0 0 1 1.5-.9l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.5.9l1.7-.7 1.4 2.4a7 7 0 0 1 0 1.7Z" /></>,
    file: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6M8 13h8M8 17h8" /></>,
    briefcase: <><rect x="3" y="7" width="18" height="14" rx="2" /><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18M10 12v2h4v-2" /></>,
    graduation: <><path d="m2 10 10-6 10 6-10 6z" /><path d="M6 12v5c4 3 8 3 12 0v-5M22 10v6" /></>,
    lock: <><rect x="4" y="10" width="16" height="11" rx="2" /><path d="M8 10V7a4 4 0 1 1 8 0v3M12 14v3" /></>,
    trash: <><path d="M3 6h18M8 6V4h8v2M19 6l-1 15H6L5 6M10 11v6M14 11v6" /></>,
    plus: <path d="M12 5v14M5 12h14" />,
    arrow: <><path d="M5 12h14M13 6l6 6-6 6" /></>,
    clock: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    check: <path d="m5 12 4 4L19 6" />,
    user: <><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></>,
  }

  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  )
}

function Field({ label, value = '', placeholder, type = 'text', onChange }) {
  return (
    <label className="block min-w-0">
      <span className="mb-2 block text-xs font-medium text-[#514844]">
        {label}
      </span>
      <input
        type={type}
        {...(onChange ? { value, onChange } : { defaultValue: value })}
        placeholder={placeholder || label}
        className="h-11 w-full rounded-xl border border-[#E8DED6] bg-white px-3 text-sm text-[#332B29] outline-none transition placeholder:text-[#B3AAA4] focus:border-[#A66B50] focus:ring-2 focus:ring-[#A66B50]/10"
      />
    </label>
  )
}

function SectionCard({ number, title, children, className = '' }) {
  return (
    <section className={`rounded-[20px] border border-[#EEE8E2] bg-white p-5 sm:p-6 ${className}`}>
      <div className="mb-5 flex items-center gap-2">
        <span className="text-sm font-bold text-[#A14A32]">{number}</span>
        <h3 className="text-base font-semibold text-[#332B29]">{title}</h3>
      </div>
      {children}
    </section>
  )
}

function EmptyState({ icon, title, description, action, onAction }) {
  return (
    <div className="flex min-h-[260px] flex-col items-center justify-center rounded-2xl border border-dashed border-[#E5DCD4] bg-[#FFFCF7] px-5 py-10 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-[#E8F4EC] text-[#1E5631]">
        <Icon name={icon} className="h-7 w-7" />
      </div>
      <h3 className="text-base font-semibold text-[#332B29]">{title}</h3>
      <p className="mt-2 max-w-md text-sm leading-6 text-[#867B74]">
        {description}
      </p>
      {action && (
        <button
          type="button"
          onClick={onAction}
          className="mt-5 inline-flex items-center gap-2 rounded-full bg-[#332B29] px-5 py-3 text-sm font-medium text-white transition hover:bg-[#1E5631]"
        >
          {action}
          <Icon name="arrow" className="h-4 w-4" />
        </button>
      )}
    </div>
  )
}

function AccountSidebar({ profile, user, displayName, avatar, navigate, onEdit }) {
  const email = profile?.email || user?.email || ''
  const phone = profile?.phone_number || user?.phone_number || ''
  const city = profile?.address?.city || ''
  const street = profile?.address?.street_address || ''
  const location = [street, city].filter(Boolean).join(', ')
  const jobTitle = profile?.current_job_title || user?.job_title || 'Chưa cập nhật vị trí'

  return (
    <aside className="space-y-4">
      <section className="rounded-[20px] bg-white p-5 shadow-sm">
        <div className="mb-4 flex h-16 w-16 items-center justify-center overflow-hidden rounded-full bg-[#E6FADD] text-xl font-bold text-[#1E5631]">
          {avatar ? (
            <img src={avatar} alt={displayName} className="h-full w-full object-cover" />
          ) : (
            getInitials(displayName)
          )}
        </div>

        <h2 className="text-lg font-bold text-[#332B29]">
          {displayName}
        </h2>
        <p className="mt-1 text-sm text-[#766A63]">
          {jobTitle}
        </p>

        <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-[#D9F0E6] px-3 py-1.5 text-xs font-medium text-[#28664B]">
          <span className="h-1.5 w-1.5 rounded-full bg-[#3A966A]" />
          Hồ sơ ứng viên
        </div>

        <div className="my-5 border-t border-[#EEE8E2]" />

        <div className="space-y-4 text-sm">
          <div>
            <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-[#9C9189]">
              Liên hệ
            </p>
            <p className="break-all text-xs leading-6 text-[#514844]">
              {email || 'Chưa cập nhật email'}
            </p>
            <p className="text-xs leading-6 text-[#514844]">
              {phone || 'Chưa cập nhật số điện thoại'}
            </p>
            <p className="text-xs leading-6 text-[#514844]">
              {location || 'Chưa cập nhật địa điểm'}
            </p>
          </div>

          <div className="border-t border-[#EEE8E2] pt-4">
            <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-[#9C9189]">
              Hồ sơ nghề nghiệp
            </p>
            <p className="text-sm font-medium text-[#332B29]">
              {jobTitle}
            </p>
            <p className="mt-1 text-xs text-[#93877F]">
              {profile?.years_of_experience != null
                ? `Kinh nghiệm: ${profile.years_of_experience} năm · Trình độ: ${profile.education_level}`
                : 'Hãy bổ sung kinh nghiệm và học vấn để hoàn thiện hồ sơ.'}
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={onEdit}
          className="mt-5 w-full rounded-full bg-[#332B29] px-4 py-3 text-xs font-semibold text-white transition hover:bg-[#1E5631]"
        >
          Chỉnh sửa hồ sơ
        </button>
      </section>

      <section className="rounded-[20px] bg-[#D7F0E6] p-5">
        <h3 className="font-serif text-xl font-bold leading-snug text-[#332B29]">
          Small steps.
          <br />
          Big possibilities.
        </h3>
        <p className="mt-3 text-xs leading-5 text-[#53685D]">
          Mỗi lần cập nhật CV là một bước gần hơn tới công việc phù hợp.
        </p>
        <button
          type="button"
          onClick={() => navigate('/cv-analysis')}
          className="mt-4 flex w-full items-center justify-center gap-2 rounded-full bg-[#332B29] px-4 py-3 text-xs font-medium text-white transition hover:bg-[#1E5631]"
        >
          Phân tích CV mới
          <Icon name="arrow" className="h-3.5 w-3.5" />
        </button>
      </section>
    </aside>
  )
}

function OverviewTab({ navigate, analyses = [], savedJobs = [], analysesTotal = 0, savedJobsTotal = 0, loadingData }) {
  const totalMatched = analyses.reduce((sum, item) => sum + (item.matched_jobs_count || 0), 0)
  const statistics = [
    { label: 'CV đã phân tích', value: loadingData ? '...' : String(analysesTotal || analyses.length), icon: 'file' },
    { label: 'Việc làm đã lưu', value: loadingData ? '...' : String(savedJobsTotal || savedJobs.length), icon: 'bookmark' },
    { label: 'Công việc phù hợp', value: loadingData ? '...' : String(totalMatched), icon: 'briefcase' },
  ]

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-[#332B29]">Tổng quan</h2>
        <p className="mt-1 text-sm text-[#867B74]">
          Theo dõi hồ sơ và hoạt động tìm việc của bạn.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {statistics.map((item) => (
          <div key={item.label} className="rounded-[18px] bg-white p-5 shadow-sm">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#E8F4EC] text-[#1E5631]">
              <Icon name={item.icon} />
            </div>
            <p className="mt-4 text-2xl font-bold text-[#332B29]">{item.value}</p>
            <p className="mt-1 text-xs text-[#867B74]">{item.label}</p>
          </div>
        ))}
      </div>

      <section className="rounded-[20px] bg-white p-5 sm:p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-semibold text-[#332B29]">Lịch sử phân tích CV</h3>
            <p className="mt-1 text-xs text-[#93877F]">
              Những CV bạn đã tải lên và phân tích.
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate('/cv-analysis')}
            className="rounded-full bg-[#FFF7E9] px-4 py-2.5 text-xs font-semibold text-[#514237] transition hover:bg-[#F7EBD5]"
          >
            Phân tích CV mới
          </button>
        </div>

        {analyses.length === 0 ? (
          <EmptyState
            icon="file"
            title="Chưa có lịch sử phân tích CV"
            description="Các kết quả phân tích CV của bạn sẽ được hiển thị tại đây sau khi bạn tải lên và phân tích CV."
            action="Bắt đầu phân tích"
            onAction={() => navigate('/cv-analysis')}
          />
        ) : (
          <div className="space-y-3">
            {analyses.map((item) => (
              <div
                key={item.analysis_id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#EEE8E2] bg-[#FFFCF7] p-4"
              >
                <div>
                  <p className="text-sm font-semibold text-[#332B29]">
                    {item.target_position_title || 'Phân tích tổng quát toàn bộ việc làm'}
                  </p>
                  <p className="mt-1 text-xs text-[#867B74]">
                    Quét {item.total_jobs_scanned} tin · Đề xuất {item.matched_jobs_count} việc làm ·{' '}
                    {new Date(item.created_at).toLocaleString('vi-VN')}
                  </p>
                </div>
                <span className="rounded-full bg-[#E8F4EC] px-3 py-1 text-xs font-semibold text-[#1E5631]">
                  {item.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

function SavedJobsTab({ navigate, savedJobs = [] }) {
  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-[#332B29]">Việc làm đã lưu</h2>
        <p className="mt-1 text-sm text-[#867B74]">
          Quản lý những cơ hội nghề nghiệp bạn quan tâm.
        </p>
      </div>

      <section className="rounded-[20px] bg-white p-5 sm:p-6">
        {savedJobs.length === 0 ? (
          <EmptyState
            icon="bookmark"
            title="Bạn chưa lưu công việc nào"
            description="Khi tìm thấy công việc phù hợp, hãy lưu lại để dễ dàng xem và ứng tuyển sau."
            action="Khám phá việc làm"
            onAction={() => navigate('/jobs')}
          />
        ) : (
          <div className="space-y-3">
            {savedJobs.map((job) => (
              <div
                key={job.job_post_id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#EEE8E2] bg-[#FFFCF7] p-4"
              >
                <div>
                  <h3 className="text-sm font-semibold text-[#332B29]">{job.title}</h3>
                  <p className="mt-1 text-xs text-[#867B74]">
                    {job.company_name} · {job.city || job.workplace_type}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => navigate('/jobs')}
                  className="rounded-full bg-[#332B29] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#1E5631]"
                >
                  Xem việc làm
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

function SettingsTab({ profile, user, onProfileUpdated }) {
  const buildFormState = (prof) => ({
    full_name: prof?.full_name || user?.full_name || user?.username || '',
    email: prof?.email || user?.email || '',
    phone_number: prof?.phone_number || '',
    current_job_title: prof?.current_job_title || '',
    years_of_experience: String(prof?.years_of_experience ?? 0),
    education_level: prof?.education_level || 'BACHELOR',
    street_address: prof?.address?.street_address || '',
    city: prof?.address?.city || '',
  })

  const [formData, setFormData] = useState(() => buildFormState(profile))
  const [saving, setSaving] = useState(false)
  const [saveMsg, setSaveMsg] = useState({ type: '', text: '' })

  const updateField = (field) => (event) => {
    setFormData((prev) => ({ ...prev, [field]: event.target.value }))
  }

  const handleSave = async () => {
    setSaving(true)
    setSaveMsg({ type: '', text: '' })
    try {
      const payload = {
        full_name: formData.full_name.trim() || undefined,
        phone_number: formData.phone_number.trim() || undefined,
        current_job_title: formData.current_job_title.trim() || undefined,
        years_of_experience: Number(formData.years_of_experience) || 0,
        education_level: formData.education_level || undefined,
        ...(formData.street_address.trim() && formData.city.trim()
          ? {
              address: {
                street_address: formData.street_address.trim(),
                city: formData.city.trim(),
                country: 'Việt Nam',
              },
            }
          : {}),
      }
      const updated = await updateMyCandidateProfile(payload)
      onProfileUpdated?.(updated)
      setSaveMsg({ type: 'success', text: 'Đã cập nhật hồ sơ thành công.' })
    } catch (err) {
      setSaveMsg({ type: 'error', text: err.message || 'Không thể lưu hồ sơ.' })
    } finally {
      setSaving(false)
    }
  }

  const handleReset = () => {
    setFormData(buildFormState(profile))
    setSaveMsg({ type: '', text: '' })
  }

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-[#332B29]">Cài đặt tài khoản</h2>
        <p className="mt-1 text-sm text-[#867B74]">
          Quản lý thông tin cá nhân và hồ sơ nghề nghiệp trên CView.
        </p>
      </div>

      <SectionCard number="01" title="Thông tin cá nhân">
        <div className="mb-5 flex flex-wrap items-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-[#E6FADD] text-lg font-bold text-[#1E5631]">
            {getInitials(formData.full_name)}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Field label="Họ và tên" value={formData.full_name} onChange={updateField('full_name')} />
          <Field label="Email liên hệ" value={formData.email} type="email" />
          <Field label="Số điện thoại" value={formData.phone_number} onChange={updateField('phone_number')} />
          <Field label="Địa chỉ (Số nhà, đường)" value={formData.street_address} onChange={updateField('street_address')} />
          <Field label="Tỉnh / Thành phố" value={formData.city} onChange={updateField('city')} />
        </div>
      </SectionCard>

      <SectionCard number="02" title="Công việc và học vấn">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Field
            label="Vị trí công việc hiện tại"
            value={formData.current_job_title}
            placeholder="Ví dụ: Backend Developer"
            onChange={updateField('current_job_title')}
          />
          <Field
            label="Số năm kinh nghiệm"
            type="number"
            value={formData.years_of_experience}
            onChange={updateField('years_of_experience')}
          />
          <label className="block min-w-0">
            <span className="mb-2 block text-xs font-medium text-[#514844]">
              Trình độ học vấn cao nhất
            </span>
            <select
              value={formData.education_level}
              onChange={updateField('education_level')}
              className="h-11 w-full rounded-xl border border-[#E8DED6] bg-white px-3 text-sm text-[#332B29] outline-none transition focus:border-[#A66B50]"
            >
              <option value="HIGH_SCHOOL">Trung học phổ thông</option>
              <option value="ASSOCIATE">Cao đẳng</option>
              <option value="BACHELOR">Đại học / Cử nhân / Kỹ sư</option>
              <option value="MASTER">Thạc sĩ</option>
              <option value="DOCTORATE">Tiến sĩ</option>
              <option value="OTHER">Khác</option>
            </select>
          </label>
        </div>

        {saveMsg.text && (
          <p
            role="alert"
            className={`mt-4 rounded-xl px-4 py-2.5 text-xs font-medium ${
              saveMsg.type === 'success'
                ? 'bg-[#D9F0E6] text-[#1E5631]'
                : 'bg-red-50 text-red-600'
            }`}
          >
            {saveMsg.text}
          </p>
        )}

        <div className="mt-5 flex flex-wrap justify-end gap-3 border-t border-[#EEE8E2] pt-5">
          <button
            type="button"
            onClick={handleReset}
            disabled={saving}
            className="rounded-full bg-[#FFF7E9] px-6 py-3 text-xs font-medium text-[#514237] transition hover:bg-[#F7EBD5]"
          >
            Hủy thay đổi
          </button>
          <button
            type="button"
            onClick={handleSave}
            disabled={saving}
            className="rounded-full bg-[#332B29] px-7 py-3 text-xs font-semibold text-white transition hover:bg-[#1E5631] disabled:opacity-50"
          >
            {saving ? 'Đang lưu...' : 'Lưu hồ sơ'}
          </button>
        </div>
      </SectionCard>
    </div>
  )
}

export default function CandidateAccountPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('overview')
  const [profile, setProfile] = useState(null)
  const [analyses, setAnalyses] = useState([])
  const [savedJobs, setSavedJobs] = useState([])
  const [analysesTotal, setAnalysesTotal] = useState(0)
  const [savedJobsTotal, setSavedJobsTotal] = useState(0)
  const [loadingData, setLoadingData] = useState(false)

  const isCandidate = isAuthenticated && user?.roles?.includes('CANDIDATE')

  useEffect(() => {
    if (!loading && !isAuthenticated) {
      navigate('/login', { replace: true })
    }
  }, [loading, isAuthenticated, navigate])

  useEffect(() => {
    if (!isCandidate) return undefined
    let active = true
    const timer = setTimeout(() => {
      setLoadingData(true)
      Promise.allSettled([
        getMyCandidateProfile(),
        listMyAnalyses({ page: 1, limit: 10 }),
        getMySavedJobs({ page: 1, limit: 10 }),
      ]).then(([profRes, ansRes, savedRes]) => {
        if (!active) return
        if (profRes.status === 'fulfilled' && profRes.value) {
          setProfile(profRes.value)
        }
        if (ansRes.status === 'fulfilled') {
          const ansItems = Array.isArray(ansRes.value?.items)
            ? ansRes.value.items
            : Array.isArray(ansRes.value)
              ? ansRes.value
              : []
          setAnalyses(ansItems)
          setAnalysesTotal(ansRes.value?.total ?? ansItems.length)
        }
        if (savedRes.status === 'fulfilled') {
          const savedItems = Array.isArray(savedRes.value?.items)
            ? savedRes.value.items
            : Array.isArray(savedRes.value)
              ? savedRes.value
              : []
          setSavedJobs(savedItems)
          setSavedJobsTotal(savedRes.value?.total ?? savedItems.length)
        }
        setLoadingData(false)
      })
    }, 0)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [isCandidate])

  if (loading) {
    return (
      <main className="mx-auto min-h-[60vh] max-w-[720px] px-6 py-16 text-center text-sm text-[#867B74]">
        Đang kiểm tra thông tin tài khoản...
      </main>
    )
  }

  if (!isAuthenticated) {
    return null
  }

  if (!isCandidate) {
    return (
      <main className="mx-auto min-h-[60vh] max-w-[720px] px-6 py-12">
        <div className="rounded-3xl border border-[#EEE8E2] bg-white p-8 text-center shadow-sm">
          <h1 className="text-2xl font-semibold text-[#332B29]">Không có quyền truy cập</h1>
          <p className="mt-2 text-sm text-[#867B74]">Tài khoản hiện tại không có quyền truy cập trang cá nhân ứng viên.</p>
          <button
            type="button"
            onClick={() => navigate('/')}
            className="mt-6 rounded-full bg-[#332B29] px-6 py-3 text-sm font-medium text-white transition hover:bg-[#1E5631]"
          >
            Quay về trang chủ
          </button>
        </div>
      </main>
    )
  }

  const displayName =
    profile?.full_name || user?.full_name || user?.name || user?.username || 'Ứng viên'

  const avatar =
    user?.avatar_url ||
    user?.avatar ||
    user?.profile_image ||
    user?.image_url ||
    ''

  const handleEdit = () => setActiveTab('settings')

  return (
    <main className="min-h-screen bg-transparent">
      <div className="bg-transparent">
        <div className="mx-auto max-w-[1440px] px-5 pb-5 pt-7 sm:px-8 lg:px-14">
          <h1 className="font-serif text-3xl font-bold text-[#332B29] sm:text-4xl">
            Trang cá nhân
          </h1>
        </div>
      </div>

      <div className="mx-auto grid max-w-[1440px] grid-cols-1 items-start gap-5 px-4 py-6 sm:px-6 sm:py-8 lg:grid-cols-[280px_minmax(0,1fr)] lg:gap-6 lg:px-14">
        <AccountSidebar
          profile={profile}
          user={user}
          displayName={displayName}
          avatar={avatar}
          navigate={navigate}
          onEdit={handleEdit}
        />

        <section className="min-w-0">
          <div className="mb-5 flex gap-1 overflow-x-auto rounded-full bg-white p-1.5 shadow-sm">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                aria-pressed={activeTab === tab.id}
                className={`
                  min-w-[110px] flex-1 whitespace-nowrap rounded-full px-4 py-3 text-xs font-semibold transition sm:text-sm
                  ${activeTab === tab.id
                    ? 'bg-[#332B29] text-white shadow-sm'
                    : 'text-[#786D66] hover:bg-[#FFF7E9] hover:text-[#332B29]'
                  }
                `}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {activeTab === 'overview' && (
            <OverviewTab
              navigate={navigate}
              analyses={analyses}
              savedJobs={savedJobs}
              analysesTotal={analysesTotal}
              savedJobsTotal={savedJobsTotal}
              loadingData={loadingData}
            />
          )}
          {activeTab === 'saved' && (
            <SavedJobsTab navigate={navigate} savedJobs={savedJobs} />
          )}
          {activeTab === 'settings' && (
            <SettingsTab
              key={profile?.candidate_id || 'empty'}
              profile={profile}
              user={user}
              onProfileUpdated={(updated) => setProfile(updated)}
            />
          )}
        </section>
      </div>
    </main>
  )
}
