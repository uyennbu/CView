import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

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

function AccountSidebar({ user, displayName, avatar, navigate, onEdit }) {
  const email = user?.email || user?.email_address || ''
  const phone = user?.phone || user?.phone_number || ''
  const location = user?.address || user?.location || ''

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
          {user?.job_title || user?.position || 'Ứng viên CView'}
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
              {user?.job_title || user?.position || 'Chưa cập nhật vị trí'}
            </p>
            <p className="mt-1 text-xs text-[#93877F]">
              Hãy bổ sung kinh nghiệm và học vấn để hoàn thiện hồ sơ.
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

function OverviewTab({ navigate }) {
  const statistics = [
    { label: 'CV đã phân tích', value: '—', icon: 'file' },
    { label: 'Việc làm đã lưu', value: '—', icon: 'bookmark' },
    { label: 'Công việc phù hợp', value: '—', icon: 'briefcase' },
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

        <EmptyState
          icon="file"
          title="Chưa có lịch sử phân tích CV"
          description="Các kết quả phân tích CV của bạn sẽ được hiển thị tại đây sau khi hệ thống có dữ liệu."
          action="Bắt đầu phân tích"
          onAction={() => navigate('/cv-analysis')}
        />
      </section>
    </div>
  )
}

function SavedJobsTab({ navigate }) {
  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-[#332B29]">Việc làm đã lưu</h2>
        <p className="mt-1 text-sm text-[#867B74]">
          Quản lý những cơ hội nghề nghiệp bạn quan tâm.
        </p>
      </div>

      <section className="rounded-[20px] bg-white p-5 sm:p-6">
        <EmptyState
          icon="bookmark"
          title="Bạn chưa lưu công việc nào"
          description="Khi tìm thấy công việc phù hợp, hãy lưu lại để dễ dàng xem và ứng tuyển sau."
          action="Khám phá việc làm"
          onAction={() => navigate('/jobs')}
        />
      </section>
    </div>
  )
}

function SettingsTab({ user }) {
  const [formData, setFormData] = useState({
    displayName: '',
    email: '',
    phone: '',
    address: '',
  })

  // Đồng bộ lại khi /auth/me tải xong hoặc user được cập nhật.
  useEffect(() => {
    setFormData({
      displayName: user?.full_name || user?.name || user?.username || '',
      email: user?.email || user?.email_address || '',
      phone: user?.phone || user?.phone_number || '',
      address: user?.address || user?.location || '',
    })
  }, [user])

  const updateField = (field) => (event) => {
    setFormData((prev) => ({ ...prev, [field]: event.target.value }))
  }

  const { displayName, email, phone, address } = formData

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-[#332B29]">Cài đặt tài khoản</h2>
        <p className="mt-1 text-sm text-[#867B74]">
          Quản lý thông tin cá nhân và bảo mật tài khoản.
        </p>
      </div>

      <SectionCard number="01" title="Thông tin cá nhân">
        <div className="mb-5 flex flex-wrap items-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-[#E6FADD] text-lg font-bold text-[#1E5631]">
            {getInitials(displayName)}
          </div>
          <div>
            <button
              type="button"
              disabled
              className="rounded-full bg-[#FFF7E9] px-5 py-2.5 text-xs font-medium text-[#514237] opacity-70"
            >
              Thay đổi ảnh
            </button>
            <p className="mt-1.5 text-[10px] text-[#A39991]">
              Chức năng cập nhật ảnh sẽ được kết nối sau.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Field label="Họ và tên" value={displayName} onChange={updateField('displayName')} />
          <Field label="Email liên hệ" value={email} type="email" onChange={updateField('email')} />
          <Field label="Số điện thoại" value={phone} onChange={updateField('phone')} />
          <Field label="Địa điểm" value={address} onChange={updateField('address')} />
        </div>
      </SectionCard>

      <SectionCard number="02" title="Công việc và kinh nghiệm">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Field label="Công việc hiện tại" placeholder="Ví dụ: Marketing Executive" />
          <Field label="Công ty" placeholder="Tên công ty" />
          <Field label="Bắt đầu" placeholder="MM/YYYY" />
          <Field label="Kết thúc" placeholder="Hiện tại hoặc MM/YYYY" />
        </div>

        <div className="mt-4 flex items-start gap-2 rounded-xl bg-[#D9F0E6] p-3 text-xs text-[#28664B]">
          <Icon name="check" className="mt-0.5 h-4 w-4 shrink-0" />
          <span>Thông tin công việc giúp nhà tuyển dụng hiểu rõ hơn về kinh nghiệm của bạn.</span>
        </div>

        <div className="mt-5">
          <h4 className="mb-3 text-sm font-semibold text-[#514844]">
            Kinh nghiệm trước đây
          </h4>
          <div className="rounded-xl bg-[#FFF8EB] p-4">
            <p className="text-sm font-medium text-[#514237]">Chưa có thông tin kinh nghiệm</p>
            <p className="mt-1 text-xs text-[#93877F]">
              Bạn có thể bổ sung kinh nghiệm làm việc tại đây.
            </p>
          </div>
          <button
            type="button"
            disabled
            className="mt-3 inline-flex items-center gap-2 rounded-full bg-[#FFF7E9] px-5 py-3 text-xs font-medium text-[#514237] opacity-70"
          >
            <Icon name="plus" className="h-4 w-4" />
            Thêm kinh nghiệm
          </button>
        </div>
      </SectionCard>

      <SectionCard number="03" title="Học vấn">
        <div className="space-y-4">
          <Field label="Trường / cơ sở đào tạo" placeholder="Tên trường" />
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label="Chuyên ngành" placeholder="Chuyên ngành" />
            <Field label="Bằng cấp" placeholder="Ví dụ: Cử nhân" />
            <Field label="Năm bắt đầu" placeholder="YYYY" />
            <Field label="Năm tốt nghiệp" placeholder="YYYY" />
          </div>
        </div>

        <button
          type="button"
          disabled
          className="mt-4 inline-flex items-center gap-2 rounded-full bg-[#FFF7E9] px-5 py-3 text-xs font-medium text-[#514237] opacity-70"
        >
          <Icon name="plus" className="h-4 w-4" />
          Thêm học vấn
        </button>

        <div className="mt-5 flex flex-wrap justify-end gap-3 border-t border-[#EEE8E2] pt-5">
          <button
            type="button"
            disabled
            className="rounded-full bg-[#FFF7E9] px-6 py-3 text-xs font-medium text-[#514237] opacity-70"
          >
            Hủy thay đổi
          </button>
          <button
            type="button"
            disabled
            className="rounded-full bg-[#332B29] px-7 py-3 text-xs font-semibold text-white opacity-50"
          >
            Lưu hồ sơ
          </button>
        </div>
      </SectionCard>

      <SectionCard number="04" title="Đổi mật khẩu">
        <p className="mb-5 text-xs text-[#93877F]">
          Sử dụng mật khẩu mạnh để bảo vệ tài khoản CView của bạn.
        </p>
        <div className="space-y-4">
          <Field label="Mật khẩu hiện tại" type="password" placeholder="Nhập mật khẩu hiện tại" />
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label="Mật khẩu mới" type="password" placeholder="Nhập mật khẩu mới" />
            <Field label="Xác nhận mật khẩu mới" type="password" placeholder="Nhập lại mật khẩu mới" />
          </div>
        </div>
        <button
          type="button"
          disabled
          className="mt-5 rounded-full bg-[#332B29] px-6 py-3 text-xs font-semibold text-white opacity-50"
        >
          Cập nhật mật khẩu
        </button>
        <p className="mt-2 text-[10px] text-[#A39991]">
          Chức năng đổi mật khẩu cần được kết nối với API hiện có.
        </p>
      </SectionCard>

      <section className="rounded-[20px] border border-[#F2D8CE] bg-[#FFF3EF] p-5 sm:p-6">
        <div className="mb-4 flex items-center gap-2">
          <span className="text-sm font-bold text-[#A14A32]">05</span>
          <h3 className="text-base font-semibold text-[#A14A32]">Xóa tài khoản</h3>
        </div>
        <p className="text-xs leading-6 text-[#9D6656]">
          Thao tác này có thể ảnh hưởng đến hồ sơ, lịch sử phân tích CV và việc làm đã lưu.
          Hãy cân nhắc kỹ trước khi tiếp tục.
        </p>
        <button
          type="button"
          disabled
          className="mt-4 rounded-full bg-[#A14A32] px-6 py-3 text-xs font-semibold text-white opacity-60"
        >
          Yêu cầu xóa tài khoản
        </button>
      </section>
    </div>
  )
}

export default function CandidateAccountPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('settings')

  const isCandidate = isAuthenticated && user?.roles?.includes('CANDIDATE')

  useEffect(() => {
    if (!loading && !isAuthenticated) {
      navigate('/login', { replace: true })
    }
  }, [loading, isAuthenticated, navigate])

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
    user?.full_name || user?.name || user?.username || 'Ứng viên'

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

          {activeTab === 'overview' && <OverviewTab navigate={navigate} />}
          {activeTab === 'saved' && <SavedJobsTab navigate={navigate} />}
          {activeTab === 'settings' && <SettingsTab user={user} />}
        </section>
      </div>
    </main>
  )
}