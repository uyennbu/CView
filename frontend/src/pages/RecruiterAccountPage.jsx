import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  getMyRecruiterJobs,
  getMyRecruiterProfile,
} from '../services/recruiterService'
import {
  RecruiterCompanyTab,
  RecruiterOverviewTab,
  RecruiterSettingsTab,
} from '../components/account/RecruiterProfileTabs'

const tabs = [
  { id: 'overview', label: 'Tổng quan' },
  { id: 'company', label: 'Chi tiết công ty' },
  { id: 'settings', label: 'Cài đặt' },
]

function SidebarField({ label, value, placeholder = 'Chưa cập nhật' }) {
  return (
    <div>
      <p className="text-xs font-semibold text-gray-400">{label}</p>
      <p className="mt-1.5 break-words text-sm font-semibold text-[#1A241E]">
        {value || placeholder}
      </p>
    </div>
  )
}

export default function RecruiterAccountPage() {
  const { user, isAuthenticated, loading } = useAuth()
  const navigate = useNavigate()

  const [activeTab, setActiveTab] = useState('overview')
  const [profile, setProfile] = useState(null)
  const [myJobs, setMyJobs] = useState([])
  const [nowAnchor, setNowAnchor] = useState(0)
  const [loadingData, setLoadingData] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')

  const isRecruiter = isAuthenticated && user?.roles?.includes('RECRUITER')

  useEffect(() => {
    if (!loading && !isAuthenticated) {
      navigate('/recruiter/login', { replace: true })
    }
  }, [loading, isAuthenticated, navigate])

  useEffect(() => {
    if (!isRecruiter) return undefined
    let active = true
    const timer = setTimeout(() => {
      setLoadingData(true)
      setErrorMessage('')
      setNowAnchor(Date.now())
      Promise.allSettled([
        getMyRecruiterProfile(),
        getMyRecruiterJobs({ page: 1, limit: 100 }),
      ]).then(([profRes, jobsRes]) => {
        if (!active) return
        if (profRes.status === 'fulfilled' && profRes.value) {
          setProfile(profRes.value)
        } else if (profRes.status === 'rejected') {
          setErrorMessage(profRes.reason?.message || 'Không thể tải hồ sơ nhà tuyển dụng.')
        }
        if (jobsRes.status === 'fulfilled') {
          const items = Array.isArray(jobsRes.value?.items) ? jobsRes.value.items : []
          setMyJobs(items)
        }
        setLoadingData(false)
      })
    }, 0)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [isRecruiter])

  const jobStats = useMemo(() => {
    let activeCount = 0
    let pendingCount = 0
    let expiredCount = 0
    for (const job of myJobs) {
      const deadlineMs = job.deadline ? new Date(job.deadline).getTime() : null
      const isExpired = nowAnchor > 0 && deadlineMs !== null && !Number.isNaN(deadlineMs) && deadlineMs < nowAnchor
      if (isExpired) {
        expiredCount += 1
      } else if (job.approval_status === 'APPROVED') {
        activeCount += 1
      } else if (job.approval_status === 'PENDING') {
        pendingCount += 1
      }
    }
    return { activeCount, pendingCount, expiredCount }
  }, [myJobs, nowAnchor])

  if (loading) {
    return (
      <main className="mx-auto min-h-[60vh] max-w-[720px] px-6 py-16 text-center text-sm text-gray-500">
        Đang kiểm tra thông tin tài khoản...
      </main>
    )
  }

  if (!isAuthenticated) return null

  if (!isRecruiter) {
    return (
      <main className="mx-auto min-h-[60vh] max-w-[720px] px-6 py-12">
        <div className="rounded-3xl border border-[#1E5631]/10 bg-white p-8 text-center shadow-sm">
          <h1 className="text-2xl font-extrabold text-[#1A241E]">Không có quyền truy cập</h1>
          <p className="mt-2 text-sm text-gray-500">
            Tài khoản hiện tại không có quyền truy cập trang cá nhân nhà tuyển dụng.
          </p>
          <button
            type="button"
            onClick={() => navigate('/')}
            className="mt-6 rounded-xl bg-[#1E5631] px-6 py-2.5 text-xs font-bold text-white transition hover:bg-[#174426]"
          >
            Quay về trang chủ
          </button>
        </div>
      </main>
    )
  }

  const company = profile?.company || {}
  const address = company?.address || {}
  const formattedAddress = [address.street_address, address.ward, address.city, address.country]
    .filter(Boolean)
    .join(', ')

  const name = profile?.full_name || user?.full_name || user?.username || 'Nhà tuyển dụng'
  const email = profile?.work_email || profile?.account_email || user?.email || 'Chưa cập nhật'
  const companyName = company.name || user?.company_name || 'Chưa cập nhật thông tin công ty'
  const initial = name.trim().charAt(0).toUpperCase() || 'N'

  return (
    <main className="min-h-screen bg-transparent px-4 pb-16 pt-8 text-[#1A241E] sm:px-6 lg:px-10">
      <div className="mx-auto max-w-6xl">
        {/* Header */}
        <div className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#4CAF50]">
              Tài khoản nhà tuyển dụng
            </p>
            <h1 className="mt-2 text-3xl font-extrabold tracking-tight">Trang cá nhân</h1>
            <p className="mt-2 text-sm text-gray-500">
              Quản lý hồ sơ cá nhân, thông tin doanh nghiệp và tùy chọn tài khoản.
            </p>
          </div>

          <Link
            to="/recruiter/post-job"
            style={{ color: '#FFFFFF' }}
            className="inline-flex w-fit items-center gap-2 rounded-xl bg-[#1E5631] px-4 py-2.5 text-xs font-bold !text-white shadow-sm transition hover:bg-[#174426]"
          >
            + Đăng tin tuyển dụng
          </Link>
        </div>

        {errorMessage && (
          <div role="alert" className="mb-5 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm font-semibold text-red-700">
            {errorMessage}
          </div>
        )}

        <div className="grid gap-5 lg:grid-cols-[260px_minmax(0,1fr)]">
          {/* Sidebar thông tin tài khoản */}
          <aside className="h-fit rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm">
            <div className="flex items-center gap-3 lg:flex-col lg:items-start">
              <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-[#E6FADD] text-2xl font-extrabold text-[#1E5631]">
                {initial}
              </div>

              <div className="min-w-0">
                <h2 className="truncate text-base font-extrabold">{name}</h2>
                <p className="mt-1 text-xs text-gray-500">Nhà tuyển dụng</p>
                <span className="mt-2 inline-flex rounded-full bg-[#E6FADD] px-2.5 py-1 text-[10px] font-bold text-[#1E5631]">
                  Tài khoản đang hoạt động
                </span>
              </div>
            </div>

            <div className="my-5 h-px bg-gray-100" />

            <div className="space-y-4">
              <SidebarField label="EMAIL LIÊN HỆ" value={email} />
              <SidebarField label="CHỨC VỤ" value={profile?.job_title || user?.job_title} />
              <SidebarField label="CÔNG TY" value={companyName} />
            </div>

            <button
              type="button"
              onClick={() => setActiveTab('settings')}
              className="mt-5 w-full rounded-xl border border-[#1E5631]/20 px-3 py-2.5 text-xs font-bold text-[#1E5631] transition hover:bg-[#F2FAEF]"
            >
              Chỉnh sửa hồ sơ
            </button>
          </aside>

          {/* Nội dung chính */}
          <section className="min-w-0">
            <div className="mb-4 flex gap-1 overflow-x-auto rounded-2xl border border-[#1E5631]/10 bg-white p-1.5 shadow-sm">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`shrink-0 flex-1 rounded-xl px-4 py-3 text-xs font-bold transition ${
                    activeTab === tab.id
                      ? 'bg-[#1E5631] text-white shadow-sm'
                      : 'text-gray-500 hover:bg-[#F2FAEF] hover:text-[#1E5631]'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {activeTab === 'overview' && (
              <RecruiterOverviewTab
                name={name}
                email={email}
                profile={profile}
                user={user}
                jobStats={jobStats}
                loadingData={loadingData}
              />
            )}
            {activeTab === 'company' && (
              <RecruiterCompanyTab
                company={company}
                companyName={companyName}
                formattedAddress={formattedAddress}
                onEdit={() => setActiveTab('settings')}
              />
            )}
            {activeTab === 'settings' && (
              <RecruiterSettingsTab
                key={profile?.recruiter_id || 'empty'}
                profile={profile}
                user={user}
                onProfileUpdated={(updated) => setProfile(updated)}
              />
            )}
          </section>
        </div>
      </div>
    </main>
  )
}