import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  getMyCandidateProfile,
  getMySavedJobs,
} from '../services/candidateService'
import { listMyAnalyses } from '../services/resumeService'
import {
  AccountIcon,
  CandidateOverviewTab,
  CandidateSavedJobsTab,
  CandidateSettingsTab,
} from '../components/account/CandidateProfileTabs'

function getInitials(name = '') {
  return name
    .trim()
    .split(/\s+/)
    .slice(-2)
    .map((word) => word[0])
    .join('')
    .toUpperCase() || 'U'
}

const tabs = [
  { id: 'overview', label: 'Tổng quan' },
  { id: 'saved', label: 'Việc làm đã lưu' },
  { id: 'settings', label: 'Cài đặt' },
]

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
          <AccountIcon name="arrow" className="h-3.5 w-3.5" />
        </button>
      </section>
    </aside>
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
          onEdit={() => setActiveTab('settings')}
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
            <CandidateOverviewTab
              navigate={navigate}
              analyses={analyses}
              savedJobs={savedJobs}
              analysesTotal={analysesTotal}
              savedJobsTotal={savedJobsTotal}
              loadingData={loadingData}
            />
          )}
          {activeTab === 'saved' && (
            <CandidateSavedJobsTab navigate={navigate} savedJobs={savedJobs} />
          )}
          {activeTab === 'settings' && (
            <CandidateSettingsTab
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
