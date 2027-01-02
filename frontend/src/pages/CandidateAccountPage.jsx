import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import {
  getMyApplications,
  getMyCandidateProfile,
  getMySavedJobs,
} from '../services/candidateService'
import { apiRequest } from '../services/api'
import { listMyAnalyses, listMyResumes } from '../services/resumeService'
import {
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

const EDUCATION_LABELS = {
  HIGH_SCHOOL: 'Trung học phổ thông',
  ASSOCIATE: 'Cao đẳng',
  BACHELOR: 'Đại học',
  MASTER: 'Thạc sĩ',
  DOCTORATE: 'Tiến sĩ',
  OTHER: 'Khác',
}

const SOCIAL_PLATFORMS = [
  { key: 'facebook', label: 'Facebook' },
  { key: 'linkedin', label: 'LinkedIn' },
  { key: 'github', label: 'GitHub' },
  { key: 'youtube', label: 'YouTube' },
  { key: 'blog', label: 'Blog cá nhân' },
]

function isSafeHttpUrl(url) {
  return typeof url === 'string' && /^https?:\/\/[^\s]+$/i.test(url.trim())
}

function AccountSidebar({ profile, user, displayName, avatar, onEdit }) {
  const email = profile?.email || user?.email || ''
  const phone = profile?.phone_number || user?.phone_number || ''
  const city = profile?.address?.city || ''
  const street = profile?.address?.street_address || ''
  const location = [street, city].filter(Boolean).join(', ')
  const currentJob = (profile?.current_job_title || user?.job_title || '').trim()
  const eduLabel = EDUCATION_LABELS[profile?.education_level] || profile?.education_level || 'Chưa cập nhật'
  const educationText = [eduLabel, profile?.education_major, profile?.education_school]
    .filter(Boolean)
    .join(' - ')
  const skills = Array.isArray(profile?.skills) ? profile.skills : []
  const socialLinks = SOCIAL_PLATFORMS.filter((item) =>
    isSafeHttpUrl(profile?.social_links?.[item.key])
  ).map((item) => ({
    ...item,
    url: profile.social_links[item.key].trim(),
  }))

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
        {currentJob && (
          <p className="mt-1 text-sm text-[#766A63]">
            {currentJob}
          </p>
        )}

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
            <p className="mb-2.5 text-[10px] font-semibold uppercase tracking-wider text-[#9C9189]">
              Hồ sơ nghề nghiệp
            </p>

            <div className="space-y-2 text-xs leading-relaxed text-[#514844]">
              <p>
                <span className="font-semibold text-[#332B29]">Học vấn:</span>{' '}
                {educationText}
              </p>

              <p>
                <span className="font-semibold text-[#332B29]">Kinh nghiệm:</span>{' '}
                {profile?.years_of_experience != null
                  ? `${profile.years_of_experience} năm`
                  : 'Chưa cập nhật'}
              </p>

              {currentJob && (
                <p>
                  <span className="font-semibold text-[#332B29]">Nghề nghiệp hiện tại:</span>{' '}
                  {currentJob}
                </p>
              )}

              <div>
                <p className="mb-1.5 font-semibold text-[#332B29]">Kỹ năng:</p>
                {skills.length > 0 ? (
                  <div className="flex flex-wrap gap-1.5">
                    {skills.map((skill) => (
                      <span
                        key={skill}
                        className="rounded-full border border-[#1E5631]/20 bg-[#E6FADD] px-2.5 py-0.5 text-[11px] font-medium text-[#1E5631]"
                      >
                        {skill}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="italic text-[#93877F]">
                    Chưa có kỹ năng (tải lên CV để tự động nhận diện)
                  </p>
                )}
              </div>
            </div>
          </div>

          {socialLinks.length > 0 && (
            <div className="border-t border-[#EEE8E2] pt-4">
              <p className="mb-2.5 text-[10px] font-semibold uppercase tracking-wider text-[#9C9189]">
                Mạng xã hội
              </p>
              <div className="flex flex-wrap gap-2">
                {socialLinks.map((item) => (
                  <a
                    key={item.key}
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center rounded-full border border-[#1E5631]/20 bg-[#F2FAEF] px-3 py-1 text-xs font-medium text-[#1E5631] transition hover:bg-[#E6FADD]"
                  >
                    {item.label} ↗
                  </a>
                ))}
              </div>
            </div>
          )}
        </div>

        <button
          type="button"
          onClick={onEdit}
          className="mt-5 w-full rounded-full bg-[#1E5631] px-4 py-3 text-xs font-semibold text-white transition hover:bg-[#174426]"
        >
          Chỉnh sửa hồ sơ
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
  const [resumes, setResumes] = useState([])
  const [savedJobs, setSavedJobs] = useState([])
  const [appliedJobs, setAppliedJobs] = useState([])
  const [analysesTotal, setAnalysesTotal] = useState(0)
  const [resumesTotal, setResumesTotal] = useState(0)
  const [savedJobsTotal, setSavedJobsTotal] = useState(0)
  const [domainMap, setDomainMap] = useState({})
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
        listMyAnalyses({ page: 1, limit: 50 }),
        listMyResumes({ page: 1, limit: 50 }),
        getMySavedJobs({ page: 1, limit: 100 }),
        getMyApplications({ page: 1, limit: 100 }),
        apiRequest('/jobs/catalogs/domains'),
      ]).then(([profRes, ansRes, resumesRes, savedRes, appsRes, domRes]) => {
        if (!active) return
        if (profRes.status === 'fulfilled' && profRes.value) {
          setProfile(profRes.value)
        }
        if (domRes.status === 'fulfilled' && Array.isArray(domRes.value)) {
          const map = {}
          domRes.value.forEach((d) => {
            if (d?.domain_id != null) map[d.domain_id] = d.domain_name
          })
          setDomainMap(map)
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
        if (resumesRes.status === 'fulfilled') {
          const resItems = Array.isArray(resumesRes.value?.items)
            ? resumesRes.value.items
            : Array.isArray(resumesRes.value)
              ? resumesRes.value
              : []
          setResumes(resItems)
          setResumesTotal(resumesRes.value?.total ?? resItems.length)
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
        if (appsRes.status === 'fulfilled') {
          const appItems = Array.isArray(appsRes.value?.items)
            ? appsRes.value.items
            : Array.isArray(appsRes.value)
              ? appsRes.value
              : []
          setAppliedJobs(appItems)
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
            className="mt-6 rounded-full bg-[#1E5631] px-6 py-3 text-sm font-medium text-white transition hover:bg-[#174426]"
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
        <div className="mx-auto max-w-[1440px] px-5 pb-2 pt-7 sm:px-8 lg:px-14">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#4CAF50]">
            Tài khoản ứng viên
          </p>
          <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-[#1A241E]">
            Trang cá nhân
          </h1>
          <p className="mt-2 text-sm text-gray-500">
            Quản lý hồ sơ cá nhân, lịch sử phân tích CV và tùy chọn tài khoản.
          </p>
        </div>
      </div>

      <div className="mx-auto grid max-w-[1440px] grid-cols-1 items-start gap-5 px-4 py-6 sm:px-6 sm:py-8 lg:grid-cols-[280px_minmax(0,1fr)] lg:gap-6 lg:px-14">
        <AccountSidebar
          profile={profile}
          user={user}
          displayName={displayName}
          avatar={avatar}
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
                    ? 'bg-[#1E5631] text-white shadow-sm'
                    : 'text-[#786D66] hover:bg-[#F2FAEF] hover:text-[#1E5631]'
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
              resumes={resumes}
              savedJobs={savedJobs}
              analysesTotal={analysesTotal}
              resumesTotal={resumesTotal}
              savedJobsTotal={savedJobsTotal}
              domainMap={domainMap}
              loadingData={loadingData}
              onResumeDeleted={(deletedResumeId) => {
                setResumes((prev) => prev.filter((r) => r.resume_id !== deletedResumeId))
                setResumesTotal((prev) => Math.max(0, prev - 1))
                setAnalyses((prev) => {
                  const next = prev.filter((a) => a.resume_id !== deletedResumeId)
                  const removedCount = prev.length - next.length
                  if (removedCount > 0) {
                    setAnalysesTotal((total) => Math.max(0, total - removedCount))
                  }
                  return next
                })
              }}
              onAnalysisDeleted={(deletedAnalysisId) => {
                setAnalyses((prev) => prev.filter((a) => a.analysis_id !== deletedAnalysisId))
                setAnalysesTotal((prev) => Math.max(0, prev - 1))
              }}
            />
          )}
          {activeTab === 'saved' && (
            <CandidateSavedJobsTab
              navigate={navigate}
              savedJobs={savedJobs}
              appliedJobs={appliedJobs}
            />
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