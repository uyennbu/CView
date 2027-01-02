import { useState } from 'react'
import { Link } from 'react-router-dom'
import DeleteAccountSection from './DeleteAccountSection'
import { updateMyRecruiterProfile } from '../../services/recruiterService'
import { getRecruiterVerificationStatusLabel } from '../../utils/statusLabels'

function InfoField({ label, value, placeholder = 'Chưa cập nhật' }) {
  return (
    <div>
      <p className="text-xs font-semibold text-gray-400">{label}</p>
      <p className="mt-1.5 break-words text-sm font-semibold text-[#1A241E]">
        {value || placeholder}
      </p>
    </div>
  )
}

function SectionTitle({ title, description }) {
  return (
    <div className="mb-5">
      <h2 className="text-lg font-extrabold text-[#1A241E]">{title}</h2>
      {description && (
        <p className="mt-1 text-xs text-gray-500">{description}</p>
      )}
    </div>
  )
}

function buildFormState(profile, user) {
  const company = profile?.company || {}
  const address = company?.address || {}
  return {
    full_name: profile?.full_name || user?.full_name || user?.username || '',
    job_title: profile?.job_title || user?.job_title || '',
    work_email: profile?.work_email || profile?.account_email || user?.email || '',
    phone_number: profile?.phone_number || '',
    company_name: company.name || user?.company_name || '',
    tax_code: company.tax_code || '',
    industry: company.industry || '',
    website: company.website || '',
    street_address: address.street_address || '',
    ward: address.ward || '',
    city: address.city || '',
  }
}

export function RecruiterOverviewTab({ name, email, profile, user, jobStats, loadingData }) {
  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm sm:p-6">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
          <div>
            <p className="text-xs text-gray-500">Xin chào,</p>
            <h2 className="mt-1 text-xl font-extrabold">{name}!</h2>
            <p className="mt-1 text-xs text-gray-500">
              Đây là thông tin tổng quan tài khoản tuyển dụng của bạn.
            </p>
          </div>

          <Link
            to="/recruiter/dashboard"
            className="text-xs font-bold text-[#1E5631] hover:underline"
          >
            Quản lý tin tuyển dụng →
          </Link>
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl bg-[#E6FADD] p-4">
            <p className="text-[11px] font-semibold text-[#356647]">Tin đang hoạt động</p>
            <p className="mt-2 text-3xl font-extrabold text-[#1E5631]">
              {loadingData ? '...' : jobStats.activeCount}
            </p>
            <p className="mt-1 text-[10px] text-[#548565]">Đã duyệt và còn hạn</p>
          </div>

          <div className="rounded-xl bg-[#FFF2D8] p-4">
            <p className="text-[11px] font-semibold text-[#8B682A]">Tin chờ duyệt</p>
            <p className="mt-2 text-3xl font-extrabold text-[#8B682A]">
              {loadingData ? '...' : jobStats.pendingCount}
            </p>
            <p className="mt-1 text-[10px] text-[#A18450]">Đang chờ kiểm duyệt</p>
          </div>

          <div className="rounded-xl bg-[#F1EEFF] p-4">
            <p className="text-[11px] font-semibold text-[#66569A]">Tin đã hết hạn</p>
            <p className="mt-2 text-3xl font-extrabold text-[#66569A]">
              {loadingData ? '...' : jobStats.expiredCount}
            </p>
            <p className="mt-1 text-[10px] text-[#8B7DB6]">Cần gia hạn nếu muốn đăng lại</p>
          </div>
        </div>
      </div>

      <div className="rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm sm:p-6">
        <SectionTitle
          title="Thông tin cá nhân"
          description="Thông tin người đại diện quản lý tài khoản tuyển dụng."
        />

        <div className="grid gap-5 sm:grid-cols-2">
          <InfoField label="HỌ VÀ TÊN" value={name} />
          <InfoField label="EMAIL CÔNG VIỆC" value={email} />
          <InfoField label="SỐ ĐIỆN THOẠI" value={profile?.phone_number} />
          <InfoField label="CHỨC VỤ" value={profile?.job_title || user?.job_title} />
          <InfoField label="TÊN ĐĂNG NHẬP" value={profile?.username || user?.username} />
          <InfoField label="VAI TRÒ" value="Nhà tuyển dụng" />
        </div>
      </div>
    </div>
  )
}

export function RecruiterCompanyTab({ company, companyName, formattedAddress, onEdit }) {
  return (
    <div className="rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm sm:p-6">
      <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-extrabold text-[#1A241E]">Chi tiết công ty</h2>
          <p className="mt-1 text-xs text-gray-500">
            Thông tin doanh nghiệp được sử dụng trên hồ sơ tuyển dụng.
          </p>
        </div>
        <button
          type="button"
          onClick={onEdit}
          className="rounded-xl border border-[#1E5631]/20 px-3 py-2 text-xs font-bold text-[#1E5631] transition hover:bg-[#F2FAEF]"
        >
          Chỉnh sửa trong Cài đặt
        </button>
      </div>

      <div className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-xl bg-[#F7FBF4] p-4">
        <div className="flex items-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-xl bg-[#E6FADD] text-xl font-extrabold text-[#1E5631]">
            {companyName.charAt(0)}
          </div>
          <div>
            <p className="font-extrabold">{companyName}</p>
            <p className="mt-1 text-xs text-gray-500">Hồ sơ doanh nghiệp</p>
          </div>
        </div>
        {company.verification_status && (
          <span className="rounded-full bg-white px-3 py-1 text-xs font-bold text-[#1E5631] shadow-xs">
            {getRecruiterVerificationStatusLabel(company.verification_status)}
          </span>
        )}
      </div>

      <div className="grid gap-6 sm:grid-cols-2">
        <InfoField label="TÊN CÔNG TY" value={companyName} />
        <InfoField label="LĨNH VỰC HOẠT ĐỘNG" value={company.industry} />
        <InfoField label="MÃ SỐ THUẾ" value={company.tax_code} />
        <InfoField label="WEBSITE" value={company.website} />
        <div className="sm:col-span-2">
          <InfoField label="ĐỊA CHỈ TRỤ SỞ" value={formattedAddress} />
        </div>
      </div>
    </div>
  )
}

export function RecruiterSettingsTab({ profile, user, onProfileUpdated }) {
  const [formData, setFormData] = useState(() => buildFormState(profile, user))
  const [saving, setSaving] = useState(false)
  const [saveMsg, setSaveMsg] = useState({ type: '', text: '' })
  const [notifPrefs, setNotifPrefs] = useState({
    notify_job_approval: profile?.notify_job_approval ?? true,
    notify_company_verification: profile?.notify_company_verification ?? true,
    notify_new_applications: profile?.notify_new_applications ?? true,
  })
  const [notifSaving, setNotifSaving] = useState(false)
  const [notifMsg, setNotifMsg] = useState({ type: '', text: '' })

  const updateField = (field) => (event) => {
    setFormData((prev) => ({ ...prev, [field]: event.target.value }))
  }

  const handleSave = async (event) => {
    event.preventDefault()
    setSaving(true)
    setSaveMsg({ type: '', text: '' })
    try {
      const hasStreet = Boolean(formData.street_address.trim())
      const hasCity = Boolean(formData.city.trim())
      const hasWard = Boolean(formData.ward.trim())
      if ((hasStreet || hasCity || hasWard) && !(hasStreet && hasCity)) {
        setSaveMsg({
          type: 'error',
          text: 'Vui lòng nhập đầy đủ Địa chỉ trụ sở (số nhà, đường) và Tỉnh/Thành phố để cập nhật địa chỉ.',
        })
        setSaving(false)
        return
      }
      const hasAddress = hasStreet && hasCity
      const payload = {
        full_name: formData.full_name.trim() || undefined,
        job_title: formData.job_title.trim() || undefined,
        work_email: formData.work_email.trim() || undefined,
        phone_number: formData.phone_number.trim() || undefined,
        company: {
          name: formData.company_name.trim() || undefined,
          tax_code: formData.tax_code.trim() || undefined,
          industry: formData.industry.trim() || undefined,
          website: formData.website.trim() || undefined,
          ...(hasAddress
            ? {
                address: {
                  street_address: formData.street_address.trim(),
                  ward: formData.ward.trim() || undefined,
                  city: formData.city.trim(),
                  country: 'Việt Nam',
                },
              }
            : {}),
        },
      }
      const updated = await updateMyRecruiterProfile(payload)
      onProfileUpdated?.(updated)
      setSaveMsg({ type: 'success', text: 'Đã cập nhật hồ sơ nhà tuyển dụng thành công.' })
    } catch (err) {
      setSaveMsg({ type: 'error', text: err?.message || 'Không thể lưu hồ sơ nhà tuyển dụng.' })
    } finally {
      setSaving(false)
    }
  }

  const handleReset = () => {
    setFormData(buildFormState(profile, user))
    setSaveMsg({ type: '', text: '' })
  }

  const inputClass =
    'mt-1.5 h-10 w-full rounded-xl border border-gray-200 bg-white px-3 text-sm text-[#1A241E] outline-none transition focus:border-[#1E5631] focus:ring-2 focus:ring-[#1E5631]/10'

  return (
    <div className="space-y-5">
      <form onSubmit={handleSave} className="rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm sm:p-6">
        <SectionTitle
          title="Chỉnh sửa hồ sơ & doanh nghiệp"
          description="Cập nhật thông tin người đại diện và thông tin pháp nhân công ty."
        />

        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block text-xs font-semibold text-gray-500">
            Họ và tên
            <input type="text" value={formData.full_name} onChange={updateField('full_name')} className={inputClass} required />
          </label>
          <label className="block text-xs font-semibold text-gray-500">
            Chức vụ
            <input type="text" value={formData.job_title} onChange={updateField('job_title')} className={inputClass} required />
          </label>
          <label className="block text-xs font-semibold text-gray-500">
            Email công việc
            <input type="email" value={formData.work_email} onChange={updateField('work_email')} className={inputClass} required />
          </label>
          <label className="block text-xs font-semibold text-gray-500">
            Số điện thoại
            <input type="text" value={formData.phone_number} onChange={updateField('phone_number')} placeholder="09xxxxxxxx" className={inputClass} />
          </label>
        </div>

        <div className="mt-5 border-t border-gray-100 pt-4">
          <p className="mb-3 text-xs font-bold uppercase tracking-wider text-[#1E5631]">
            Thông tin doanh nghiệp
          </p>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block text-xs font-semibold text-gray-500">
              Tên công ty
              <input type="text" value={formData.company_name} onChange={updateField('company_name')} className={inputClass} required />
            </label>
            <label className="block text-xs font-semibold text-gray-500">
              Mã số thuế (bắt buộc khi xác thực)
              <input type="text" value={formData.tax_code} onChange={updateField('tax_code')} placeholder="VD: 0312345678" className={inputClass} />
            </label>
            <label className="block text-xs font-semibold text-gray-500">
              Ngành nghề
              <input type="text" value={formData.industry} onChange={updateField('industry')} className={inputClass} required />
            </label>
            <label className="block text-xs font-semibold text-gray-500">
              Website (http/https)
              <input type="url" value={formData.website} onChange={updateField('website')} placeholder="https://example.com" className={inputClass} />
            </label>
            <label className="block text-xs font-semibold text-gray-500 sm:col-span-2">
              Địa chỉ trụ sở (số nhà, đường)
              <input type="text" value={formData.street_address} onChange={updateField('street_address')} className={inputClass} />
            </label>
            <label className="block text-xs font-semibold text-gray-500">
              Phường / Xã
              <input type="text" value={formData.ward} onChange={updateField('ward')} className={inputClass} />
            </label>
            <label className="block text-xs font-semibold text-gray-500">
              Tỉnh / Thành phố
              <input type="text" value={formData.city} onChange={updateField('city')} className={inputClass} />
            </label>
          </div>
        </div>

        {saveMsg.text && (
          <p
            role="alert"
            className={`mt-4 rounded-xl px-4 py-2.5 text-xs font-semibold ${
              saveMsg.type === 'success' ? 'bg-[#E6FADD] text-[#1E5631]' : 'bg-red-50 text-red-600'
            }`}
          >
            {saveMsg.text}
          </p>
        )}

        <div className="mt-5 flex flex-wrap justify-end gap-2 border-t border-gray-100 pt-4">
          <button
            type="button"
            onClick={handleReset}
            disabled={saving}
            className="rounded-xl border border-gray-200 px-4 py-2.5 text-xs font-bold text-gray-600 transition hover:bg-gray-50 disabled:opacity-50"
          >
            Hủy thay đổi
          </button>
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-[#1E5631] px-5 py-2.5 text-xs font-bold text-white transition hover:bg-[#174426] disabled:opacity-50"
          >
            {saving ? 'Đang lưu...' : 'Lưu hồ sơ'}
          </button>
        </div>
      </form>

      <div className="rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm sm:p-6">
        <SectionTitle
          title="Cài đặt thông báo"
          description="Chọn loại thông báo bạn muốn nhận trên tài khoản Nhà tuyển dụng."
        />

        {[
          {
            id: 'notify_job_approval',
            label: 'Trạng thái kiểm duyệt tin tuyển dụng',
            desc: 'Thông báo trên web khi Admin phê duyệt hoặc từ chối bài đăng tuyển dụng.',
          },
          {
            id: 'notify_company_verification',
            label: 'Trạng thái xác thực doanh nghiệp',
            desc: 'Thông báo trên web khi Admin duyệt hoặc từ chối xác thực mã số thuế doanh nghiệp.',
          },
          {
            id: 'notify_new_applications',
            label: 'Ứng viên mới ứng tuyển',
            desc: 'Thông báo trên web ngay khi có ứng viên nộp hồ sơ vào bài đăng của bạn.',
          },
        ].map((item) => (
          <label
            key={item.id}
            className="flex cursor-pointer items-center justify-between gap-4 border-t border-gray-100 py-4 first:border-0"
          >
            <span>
              <span className="block text-sm font-bold">{item.label}</span>
              <span className="mt-1 block text-xs text-gray-500">{item.desc}</span>
            </span>
            <input
              type="checkbox"
              disabled={notifSaving}
              checked={Boolean(notifPrefs[item.id])}
              onChange={async (event) => {
                const checked = event.target.checked
                const prevPrefs = notifPrefs
                const nextPrefs = { ...notifPrefs, [item.id]: checked }
                setNotifPrefs(nextPrefs)
                setNotifSaving(true)
                setNotifMsg({ type: '', text: '' })
                try {
                  const updated = await updateMyRecruiterProfile({ [item.id]: checked })
                  onProfileUpdated?.(updated)
                  setNotifMsg({ type: 'success', text: 'Đã lưu cài đặt thông báo.' })
                } catch (err) {
                  setNotifPrefs(prevPrefs)
                  setNotifMsg({
                    type: 'error',
                    text: err?.message || 'Không thể cập nhật cài đặt thông báo.',
                  })
                } finally {
                  setNotifSaving(false)
                }
              }}
              className="h-4 w-4 accent-[#1E5631]"
            />
          </label>
        ))}

        {notifMsg.text && (
          <p
            role="status"
            className={`mt-2 rounded-xl px-4 py-2 text-xs font-medium ${
              notifMsg.type === 'success'
                ? 'bg-[#D9F0E6] text-[#1E5631]'
                : 'bg-red-50 text-red-600'
            }`}
          >
            {notifMsg.text}
          </p>
        )}
      </div>

      <DeleteAccountSection />
    </div>
  )
}
