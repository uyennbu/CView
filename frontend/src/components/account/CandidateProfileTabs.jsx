import { useState } from 'react'
import { updateMyCandidateProfile } from '../../services/candidateService'

function getInitials(name = '') {
  return name
    .trim()
    .split(/\s+/)
    .slice(-2)
    .map((word) => word[0])
    .join('')
    .toUpperCase() || 'U'
}

export function AccountIcon({ name, className = 'h-5 w-5' }) {
  const paths = {
    file: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6M8 13h8M8 17h8" /></>,
    bookmark: <path d="M6 4.5A1.5 1.5 0 0 1 7.5 3h9A1.5 1.5 0 0 1 18 4.5V21l-6-4-6 4z" />,
    briefcase: <><rect x="3" y="7" width="18" height="14" rx="2" /><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18M10 12v2h4v-2" /></>,
    arrow: <><path d="M5 12h14M13 6l6 6-6 6" /></>,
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

function Field({ label, value = '', placeholder, type = 'text', onChange, readOnly = false }) {
  return (
    <label className="block min-w-0">
      <span className="mb-2 block text-xs font-medium text-[#514844]">
        {label}
      </span>
      <input
        type={type}
        readOnly={readOnly}
        {...(onChange ? { value, onChange } : { defaultValue: value })}
        placeholder={placeholder || label}
        className={`h-11 w-full rounded-xl border border-[#E8DED6] px-3 text-sm text-[#332B29] outline-none transition placeholder:text-[#B3AAA4] focus:border-[#1E5631] focus:ring-2 focus:ring-[#1E5631]/10 ${readOnly ? 'bg-[#FAF6F2] text-[#786D66]' : 'bg-white'}`}
      />
    </label>
  )
}

function SectionCard({ number, title, children, className = '' }) {
  return (
    <section className={`rounded-[20px] border border-[#EEE8E2] bg-white p-5 sm:p-6 ${className}`}>
      <div className="mb-5 flex items-center gap-2">
        <span className="text-sm font-bold text-[#1E5631]">{number}</span>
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
        <AccountIcon name={icon} className="h-7 w-7" />
      </div>
      <h3 className="text-base font-semibold text-[#332B29]">{title}</h3>
      <p className="mt-2 max-w-md text-sm leading-6 text-[#867B74]">
        {description}
      </p>
      {action && (
        <button
          type="button"
          onClick={onAction}
          className="mt-5 inline-flex items-center gap-2 rounded-full bg-[#1E5631] px-5 py-3 text-sm font-medium text-white transition hover:bg-[#174426]"
        >
          {action}
          <AccountIcon name="arrow" className="h-4 w-4" />
        </button>
      )}
    </div>
  )
}

export function CandidateOverviewTab({
  navigate,
  analyses = [],
  savedJobs = [],
  analysesTotal = 0,
  savedJobsTotal = 0,
  loadingData,
}) {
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
              <AccountIcon name={item.icon} />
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
            className="rounded-full bg-[#E6FADD] px-4 py-2.5 text-xs font-semibold text-[#1E5631] transition hover:bg-[#D5F5C7]"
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

export function CandidateSavedJobsTab({ navigate, savedJobs = [] }) {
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
                  onClick={() => navigate(`/jobs?jobId=${encodeURIComponent(job.job_post_id)}`)}
                  className="rounded-full bg-[#1E5631] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#174426]"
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

export function CandidateSettingsTab({ profile, user, onProfileUpdated }) {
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
      const hasStreet = Boolean(formData.street_address.trim())
      const hasCity = Boolean(formData.city.trim())
      if (hasStreet !== hasCity) {
        setSaveMsg({
          type: 'error',
          text: 'Vui lòng nhập đầy đủ cả Địa chỉ chi tiết và Tỉnh/Thành phố để cập nhật địa chỉ.',
        })
        setSaving(false)
        return
      }
      const payload = {
        full_name: formData.full_name.trim() || undefined,
        phone_number: formData.phone_number.trim() || undefined,
        current_job_title: formData.current_job_title.trim() || undefined,
        years_of_experience: Number(formData.years_of_experience) || 0,
        education_level: formData.education_level || undefined,
        ...(hasStreet && hasCity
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
          <Field label="Email liên hệ" value={formData.email} type="email" readOnly />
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
              className="h-11 w-full rounded-xl border border-[#E8DED6] bg-white px-3 text-sm text-[#332B29] outline-none transition focus:border-[#1E5631] focus:ring-2 focus:ring-[#1E5631]/10"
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
            className="rounded-full bg-[#F2FAEF] px-6 py-3 text-xs font-medium text-[#1E5631] transition hover:bg-[#E2F5DC]"
          >
            Hủy thay đổi
          </button>
          <button
            type="button"
            onClick={handleSave}
            disabled={saving}
            className="rounded-full bg-[#1E5631] px-7 py-3 text-xs font-semibold text-white transition hover:bg-[#174426] disabled:opacity-50"
          >
            {saving ? 'Đang lưu...' : 'Lưu hồ sơ'}
          </button>
        </div>
      </SectionCard>
    </div>
  )
}