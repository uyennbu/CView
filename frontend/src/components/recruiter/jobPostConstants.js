export const DEFAULT_DOMAINS = [
  { domain_id: 1, domain_name: 'Phần mềm & Công nghệ thông tin' },
  { domain_id: 2, domain_name: 'Fintech & Ngân hàng số' },
  { domain_id: 3, domain_name: 'Thương mại điện tử & Logistics' },
  { domain_id: 4, domain_name: 'Marketing & Truyền thông' },
  { domain_id: 5, domain_name: 'Kinh doanh & Bán hàng (Sales/BD)' },
  { domain_id: 6, domain_name: 'Nhân sự & Tuyển dụng (HR)' },
  { domain_id: 7, domain_name: 'Thiết kế đồ họa & UI/UX' },
  { domain_id: 8, domain_name: 'Tài chính & Kế toán' },
  { domain_id: 9, domain_name: 'Dữ liệu & Trí tuệ nhân tạo (AI/Data)' },
  { domain_id: 10, domain_name: 'Dịch vụ khách hàng & Vận hành' },
]

export const DEFAULT_SKILLS = [
  { skill_id: 1, skill_name: 'Digital Marketing' },
  { skill_id: 2, skill_name: 'SEO' },
  { skill_id: 3, skill_name: 'Google Ads' },
  { skill_id: 4, skill_name: 'ReactJS' },
  { skill_id: 5, skill_name: 'Node.js' },
  { skill_id: 6, skill_name: 'Python' },
  { skill_id: 7, skill_name: 'Java Spring Boot' },
  { skill_id: 8, skill_name: 'Docker & Kubernetes' },
  { skill_id: 9, skill_name: 'SQL & Database' },
  { skill_id: 10, skill_name: 'Figma / UI-UX' },
  { skill_id: 11, skill_name: 'Quản trị nhân sự' },
  { skill_id: 12, skill_name: 'Kỹ năng bán hàng' },
]

export const DEFAULT_CERTIFICATES = [
  { certificate_id: 1, certificate_name: 'IELTS' },
  { certificate_id: 2, certificate_name: 'TOEIC' },
  { certificate_id: 3, certificate_name: 'ISTQB Foundation' },
  { certificate_id: 4, certificate_name: 'AWS Certified Solutions Architect' },
  { certificate_id: 5, certificate_name: 'JLPT' },
]

export const JOB_TYPES = [
  { value: 'FULL_TIME', label: 'Toàn thời gian (Full-time)' },
  { value: 'PART_TIME', label: 'Bán thời gian (Part-time)' },
  { value: 'INTERNSHIP', label: 'Thực tập (Internship)' },
  { value: 'CONTRACT', label: 'Hợp đồng (Contract)' },
  { value: 'FREELANCE', label: 'Freelance' },
]

export const WORKPLACE_TYPES = [
  { value: 'ON_SITE', label: 'Làm việc tại văn phòng (Onsite)' },
  { value: 'HYBRID', label: 'Linh hoạt (Hybrid)' },
  { value: 'REMOTE', label: 'Từ xa (Remote)' },
]

export const EDUCATION_LEVELS = [
  { value: 'NONE', label: 'Không yêu cầu' },
  { value: 'HIGH_SCHOOL', label: 'Trung học phổ thông' },
  { value: 'ASSOCIATE', label: 'Cao đẳng' },
  { value: 'BACHELOR', label: 'Đại học trở lên' },
  { value: 'MASTER', label: 'Thạc sĩ' },
]

export function getDefaultDeadlineDate() {
  const date = new Date(Date.now() + 30 * 24 * 60 * 60 * 1000)
  return date.toISOString().split('T')[0]
}

export function buildJobPostPayload(formData, skillsCatalog, certificatesCatalog) {
  if (!formData.title.trim()) {
    return { error: 'Vui lòng nhập tiêu đề công việc.' }
  }
  if (!formData.domainId) {
    return { error: 'Vui lòng chọn ngành nghề trong danh mục.' }
  }
  if (!formData.city) {
    return { error: 'Vui lòng chọn tỉnh / thành phố làm việc.' }
  }
  if (!formData.isSalaryNegotiable && (!formData.salaryMin || !formData.salaryMax)) {
    return { error: 'Vui lòng nhập mức lương tối thiểu và tối đa hoặc chọn Thỏa thuận.' }
  }
  if (
    !formData.isSalaryNegotiable &&
    Number(formData.salaryMax) < Number(formData.salaryMin)
  ) {
    return { error: 'Mức lương tối đa phải lớn hơn hoặc bằng mức lương tối thiểu.' }
  }
  if (!formData.deadline || new Date(formData.deadline) <= new Date()) {
    return { error: 'Hạn nộp hồ sơ phải nằm trong tương lai.' }
  }
  if (!formData.description.trim() || formData.description.trim().length < 10) {
    return { error: 'Vui lòng nhập mô tả chi tiết công việc (tối thiểu 10 ký tự).' }
  }
  if (!formData.requirements.trim() || formData.requirements.trim().length < 5) {
    return { error: 'Vui lòng nhập yêu cầu ứng viên (tối thiểu 5 ký tự).' }
  }

  const mappedSkillsPayload = formData.selectedSkills.map((item) => {
    const matched = skillsCatalog.find(
      (s) => (s.skill_name || s.name || '').toLowerCase() === item.name.toLowerCase()
    )
    if (!matched) return null
    return {
      skill_id: matched.skill_id ?? matched.id,
      requirement_type: item.requirementType,
      min_years_experience: Number(formData.experienceYearsMin) || 0,
    }
  })

  if (mappedSkillsPayload.some((skill) => !skill || skill.skill_id == null)) {
    return { error: 'Vui lòng chọn kỹ năng hợp lệ trong danh mục.' }
  }

  const filledCerts = formData.certificates.filter((c) => c.name.trim())
  const mappedCertificatesPayload = []
  const certScoreNotes = []

  for (const certItem of filledCerts) {
    const cleanName = certItem.name.trim()
    const cleanScore = certItem.score.trim()
    certScoreNotes.push(
      cleanScore
        ? `${cleanName} (Điểm/Mức: ${cleanScore}${certItem.isMandatory ? ' - Bắt buộc' : ''})`
        : `${cleanName}${certItem.isMandatory ? ' (Bắt buộc)' : ''}`
    )

    const matchedCert = certificatesCatalog.find(
      (c) => (c.certificate_name || c.name || '').toLowerCase() === cleanName.toLowerCase()
    )
    if (
      matchedCert &&
      !mappedCertificatesPayload.some(
        (x) => x.certificate_id === (matchedCert.certificate_id ?? matchedCert.id)
      )
    ) {
      mappedCertificatesPayload.push({
        certificate_id: matchedCert.certificate_id ?? matchedCert.id,
        is_mandatory: Boolean(certItem.isMandatory),
      })
    }
  }

  const finalRequirements =
    certScoreNotes.length > 0
      ? `${formData.requirements.trim()}\n\nChứng chỉ yêu cầu:\n- ${certScoreNotes.join('\n- ')}`
      : formData.requirements.trim()

  return {
    payload: {
      title: formData.title.trim(),
      position: (formData.position.trim() || formData.title.trim()).slice(0, 100),
      job_description: formData.description.trim(),
      requirements: finalRequirements,
      benefits: formData.benefits.trim() || null,
      job_type: formData.jobType,
      workplace_type: formData.workplaceType,
      salary_min: formData.isSalaryNegotiable ? null : Number(formData.salaryMin),
      salary_max: formData.isSalaryNegotiable ? null : Number(formData.salaryMax),
      is_salary_negotiable: formData.isSalaryNegotiable,
      experience_years_min: Number(formData.experienceYearsMin) || 0,
      required_education: formData.requiredEducation,
      deadline: new Date(`${formData.deadline}T23:59:59`).toISOString(),
      domain_ids: [Number(formData.domainId)],
      skills: mappedSkillsPayload,
      certificates: mappedCertificatesPayload,
      address: {
        street_address: formData.streetAddress.trim() || 'Trụ sở văn phòng công ty',
        city: formData.city,
        country: 'Việt Nam',
      },
    },
  }
}
