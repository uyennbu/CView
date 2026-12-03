import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  buildJobPostPayload,
  DEFAULT_CERTIFICATES,
  DEFAULT_DOMAINS,
  DEFAULT_SKILLS,
  getDefaultDeadlineDate,
} from '../components/recruiter/jobPostConstants'
import {
  JobDescriptionSection,
  JobGeneralInfoSection,
  JobLocationSalarySection,
} from '../components/recruiter/JobPostInfoSections'
import {
  JobCertificatesSection,
  JobSkillsSection,
} from '../components/recruiter/JobPostSkillsCertsSection'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'

export default function RecruiterPostJobPage() {
  const { isAuthenticated, user, loading } = useAuth()
  const navigate = useNavigate()

  const [domainsCatalog, setDomainsCatalog] = useState(DEFAULT_DOMAINS)
  const [skillsCatalog, setSkillsCatalog] = useState(DEFAULT_SKILLS)
  const [certificatesCatalog, setCertificatesCatalog] = useState(DEFAULT_CERTIFICATES)

  const [formData, setFormData] = useState({
    title: '',
    position: '',
    domainId: '',
    jobType: 'FULL_TIME',
    workplaceType: 'ON_SITE',
    experienceYearsMin: '0',
    requiredEducation: 'BACHELOR',
    deadline: getDefaultDeadlineDate(),
    city: '',
    streetAddress: '',
    salaryMin: '',
    salaryMax: '',
    isSalaryNegotiable: false,
    selectedSkills: [],
    newSkillInput: '',
    newSkillType: 'MANDATORY',
    certificates: [{ name: '', score: '', isMandatory: false }],
    description: '',
    requirements: '',
    benefits: '',
  })
  const [formError, setFormError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  useEffect(() => {
    apiRequest('/jobs/catalogs/domains')
      .then((data) => {
        if (Array.isArray(data) && data.length > 0) setDomainsCatalog(data)
      })
      .catch(() => {})

    apiRequest('/jobs/catalogs/skills')
      .then((data) => {
        if (Array.isArray(data) && data.length > 0) setSkillsCatalog(data)
      })
      .catch(() => {})

    apiRequest('/jobs/catalogs/certificates')
      .then((data) => {
        if (Array.isArray(data) && data.length > 0) setCertificatesCatalog(data)
      })
      .catch(() => {})
  }, [])

  const isRecruiter = isAuthenticated && user?.roles?.includes('RECRUITER')

  const handleAddSkill = (e) => {
    if (e.key === 'Enter' || e.type === 'click') {
      e.preventDefault()
      const val = formData.newSkillInput.trim()
      if (!val) return

      const matched = skillsCatalog.find(
        (skill) =>
          (skill.skill_name || skill.name || '').toLowerCase() === val.toLowerCase()
      )
      if (!matched) {
        setFormError('Vui lòng chọn kỹ năng có trong danh mục gợi ý.')
        return
      }

      const skillName = matched.skill_name || matched.name
      if (!skillName) {
        setFormError('Kỹ năng trong danh mục không hợp lệ.')
        return
      }

      if (formData.selectedSkills.some((s) => s.name === skillName)) {
        setFormData((prev) => ({ ...prev, newSkillInput: '' }))
        setFormError('')
        return
      }

      setFormData((prev) => ({
        ...prev,
        selectedSkills: [
          ...prev.selectedSkills,
          { name: skillName, requirementType: prev.newSkillType },
        ],
        newSkillInput: '',
      }))
      setFormError('')
    }
  }

  const handleRemoveSkill = (skillName) => {
    setFormData((prev) => ({
      ...prev,
      selectedSkills: prev.selectedSkills.filter((s) => s.name !== skillName),
    }))
  }

  const handleCertChange = (index, field, value) => {
    setFormData((prev) => ({
      ...prev,
      certificates: prev.certificates.map((cert, idx) =>
        idx === index ? { ...cert, [field]: value } : cert
      ),
    }))
  }

  const handleAddCertificateRow = () => {
    setFormData((prev) => ({
      ...prev,
      certificates: [
        ...prev.certificates,
        { name: '', score: '', isMandatory: false },
      ],
    }))
  }

  const handleRemoveCertificateRow = (index) => {
    setFormData((prev) => ({
      ...prev,
      certificates:
        prev.certificates.length <= 1
          ? [{ name: '', score: '', isMandatory: false }]
          : prev.certificates.filter((_, idx) => idx !== index),
    }))
  }

  const handleSubmitJob = async (e) => {
    e.preventDefault()
    setFormError('')
    setSuccessMessage('')

    const { error, payload: postPayload } = buildJobPostPayload(
      formData,
      skillsCatalog,
      certificatesCatalog
    )
    if (error) {
      setFormError(error)
      return
    }

    setIsSubmitting(true)

    try {
      const response = await apiRequest('/jobs', {
        method: 'POST',
        body: JSON.stringify(postPayload),
      })

      setSuccessMessage(
        `Đã đăng bài "${response.title || formData.title}" thành công (Chờ kiểm duyệt)!`
      )
      setTimeout(() => {
        navigate('/recruiter/dashboard')
      }, 1000)
    } catch (err) {
      setFormError(
        err.message || 'Không thể lưu tin tuyển dụng. Vui lòng kiểm tra lại thông tin.'
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  if (loading) {
    return (
      <main className="mx-auto max-w-[980px] px-6 py-16 text-center text-sm text-gray-500">
        Đang tải...
      </main>
    )
  }

  if (!isRecruiter) {
    return (
      <main className="mx-auto max-w-[720px] px-6 py-12">
        <div className="rounded-2xl border border-gray-100 bg-white p-8 text-center shadow-sm">
          <h1 className="text-2xl font-extrabold text-[#1A241E]">
            Đăng nhập Nhà tuyển dụng
          </h1>
          <p className="mt-2 text-sm text-gray-600">
            Vui lòng đăng nhập bằng tài khoản Nhà tuyển dụng để tạo và quản lý bài đăng tuyển dụng.
          </p>
          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
            <Link
              to="/recruiter/login"
              className="rounded-xl bg-[#1E5631] px-5 py-2.5 text-sm font-bold !text-white transition hover:bg-[#2b7a46]"
            >
              Đăng nhập Nhà tuyển dụng
            </Link>
            <Link
              to="/recruiter/register"
              className="rounded-xl border border-gray-200 bg-white px-5 py-2.5 text-sm font-semibold text-gray-700 transition hover:bg-gray-50"
            >
              Đăng ký doanh nghiệp
            </Link>
          </div>
        </div>
      </main>
    )
  }

  const inputClass =
    'w-full rounded-xl border border-gray-200 bg-white px-4 py-3 text-sm text-gray-800 placeholder-gray-400 transition focus:border-[#059669] focus:ring-1 focus:ring-[#059669] focus:outline-none'

  return (
    <main className="mx-auto max-w-[980px] px-6 py-6 md:px-10">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#E6FADD] text-[#1E5631]">
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.5" d="M12 4v16m8-8H4" />
            </svg>
          </div>
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight text-[#1A241E] lg:text-3xl">
              Đăng bài tuyển dụng
            </h1>
            <p className="text-sm text-gray-500">
              Cung cấp đầy đủ thông tin để kết nối chính xác với ứng viên phù hợp.
            </p>
          </div>
        </div>

        <Link
          to="/recruiter/dashboard"
          className="rounded-xl border border-gray-200 bg-white px-4 py-2 text-xs font-semibold text-gray-700 shadow-2xs transition hover:bg-gray-50"
        >
          ← Quay lại Tổng quan
        </Link>
      </div>

      <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm sm:p-8">
        {formError && (
          <div
            role="alert"
            className="mb-5 rounded-xl border border-red-200 bg-red-50 p-4 text-xs font-semibold text-red-600"
          >
            {formError}
          </div>
        )}

        {successMessage && (
          <div
            role="status"
            className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs font-semibold text-emerald-700"
          >
            {successMessage}
          </div>
        )}

        <form onSubmit={handleSubmitJob} className="space-y-8">
          <JobGeneralInfoSection
            formData={formData}
            setFormData={setFormData}
            domainsCatalog={domainsCatalog}
            inputClass={inputClass}
          />

          <JobLocationSalarySection
            formData={formData}
            setFormData={setFormData}
            inputClass={inputClass}
          />

          <JobSkillsSection
            formData={formData}
            setFormData={setFormData}
            skillsCatalog={skillsCatalog}
            onAddSkill={handleAddSkill}
            onRemoveSkill={handleRemoveSkill}
          />

          <JobCertificatesSection
            certificates={formData.certificates}
            certificatesCatalog={certificatesCatalog}
            inputClass={inputClass}
            onCertChange={handleCertChange}
            onAddRow={handleAddCertificateRow}
            onRemoveRow={handleRemoveCertificateRow}
          />

          <JobDescriptionSection
            formData={formData}
            setFormData={setFormData}
            inputClass={inputClass}
          />

          <div className="flex items-center justify-end gap-3 border-t border-gray-100 pt-5">
            <Link
              to="/recruiter/dashboard"
              className="rounded-xl border border-gray-200 bg-white px-5 py-2.5 text-sm font-semibold text-gray-700 shadow-2xs transition hover:bg-gray-50"
            >
              Hủy
            </Link>

            <button
              type="submit"
              disabled={isSubmitting}
              className="flex cursor-pointer items-center gap-2 rounded-xl bg-[#059669] px-7 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-[#047857] active:scale-95 disabled:opacity-50"
            >
              {isSubmitting ? 'Đang lưu...' : 'Đăng tuyển'}
            </button>
          </div>
        </form>
      </div>
    </main>
  )
}
