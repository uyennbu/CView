import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const tabs = [
  { id: 'overview', label: 'Tổng quan' },
  { id: 'company', label: 'Chi tiết công ty' },
  { id: 'settings', label: 'Cài đặt' },
]

function Field({ label, value, placeholder = 'Chưa cập nhật' }) {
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

export default function RecruiterAccountPage() {
  const { user } = useAuth()

  const [activeTab, setActiveTab] = useState('overview')
  const [editing, setEditing] = useState(false)

  const [settings, setSettings] = useState({
    email: true,
    job: true,
    candidate: false,
    marketing: false,
  })

  const name = user?.full_name || user?.username || 'Nhà tuyển dụng'
  const email = user?.email || 'Chưa cập nhật'

  const companyName =
    user?.company_name ||
    user?.company?.name ||
    'Chưa cập nhật thông tin công ty'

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

            <h1 className="mt-2 text-3xl font-extrabold tracking-tight">
              Trang cá nhân
            </h1>

            <p className="mt-2 text-sm text-gray-500">
              Quản lý hồ sơ cá nhân, thông tin doanh nghiệp và tùy chọn tài khoản.
            </p>
          </div>

          <Link
            to="/recruiter/post-job"
            className="inline-flex w-fit items-center gap-2 rounded-xl bg-[#1E5631] px-4 py-2.5 text-xs font-bold text-white shadow-sm transition hover:bg-[#174426]"
          >
            + Đăng tin tuyển dụng
          </Link>
        </div>

        <div className="grid gap-5 lg:grid-cols-[260px_minmax(0,1fr)]">
          {/* Sidebar thông tin tài khoản */}
          <aside className="h-fit rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm">
            <div className="flex items-center gap-3 lg:flex-col lg:items-start">
              <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-[#E6FADD] text-2xl font-extrabold text-[#1E5631]">
                {initial}
              </div>

              <div className="min-w-0">
                <h2 className="truncate text-base font-extrabold">{name}</h2>

                <p className="mt-1 text-xs text-gray-500">
                  Nhà tuyển dụng
                </p>

                <span className="mt-2 inline-flex rounded-full bg-[#E6FADD] px-2.5 py-1 text-[10px] font-bold text-[#1E5631]">
                  Tài khoản đang hoạt động
                </span>
              </div>
            </div>

            <div className="my-5 h-px bg-gray-100" />

            <div className="space-y-4">
              <Field label="EMAIL LIÊN HỆ" value={email} />
              <Field
                label="CHỨC VỤ"
                value={user?.position || user?.job_title}
              />
              <Field label="CÔNG TY" value={companyName} />
            </div>

            <button
              type="button"
              onClick={() => {
                setActiveTab('overview')
                setEditing(true)
              }}
              className="mt-5 w-full rounded-xl border border-[#1E5631]/20 px-3 py-2.5 text-xs font-bold text-[#1E5631] transition hover:bg-[#F2FAEF]"
            >
              Chỉnh sửa hồ sơ
            </button>
          </aside>

          {/* Nội dung chính */}
          <section className="min-w-0">
            {/* Tabs */}
            <div className="mb-4 flex gap-1 overflow-x-auto rounded-2xl border border-[#1E5631]/10 bg-white p-1.5 shadow-sm">
              {tabs.map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => {
                    setActiveTab(tab.id)
                    setEditing(false)
                  }}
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

            {/* TAB 1: TỔNG QUAN */}
            {activeTab === 'overview' && (
              <div className="space-y-5">
                {/* Thống kê */}
                <div className="rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm sm:p-6">
                  <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                    <div>
                      <p className="text-xs text-gray-500">Xin chào,</p>

                      <h2 className="mt-1 text-xl font-extrabold">
                        {name}!
                      </h2>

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
                      <p className="text-[11px] font-semibold text-[#356647]">
                        Tin đang hoạt động
                      </p>
                      <p className="mt-2 text-3xl font-extrabold text-[#1E5631]">
                        —
                      </p>
                      <p className="mt-1 text-[10px] text-[#548565]">
                        Dữ liệu từ hệ thống
                      </p>
                    </div>

                    <div className="rounded-xl bg-[#FFF2D8] p-4">
                      <p className="text-[11px] font-semibold text-[#8B682A]">
                        Tin chờ duyệt
                      </p>
                      <p className="mt-2 text-3xl font-extrabold text-[#8B682A]">
                        —
                      </p>
                      <p className="mt-1 text-[10px] text-[#A18450]">
                        Đang chờ kiểm duyệt
                      </p>
                    </div>

                    <div className="rounded-xl bg-[#F1EEFF] p-4">
                      <p className="text-[11px] font-semibold text-[#66569A]">
                        Tin đã hết hạn
                      </p>
                      <p className="mt-2 text-3xl font-extrabold text-[#66569A]">
                        —
                      </p>
                      <p className="mt-1 text-[10px] text-[#8B7DB6]">
                        Cần gia hạn nếu muốn đăng lại
                      </p>
                    </div>
                  </div>

                  <p className="mt-3 text-[10px] text-gray-400">
                    Các chỉ số chưa được kết nối API riêng trong phạm vi giao diện này.
                  </p>
                </div>

                {/* Thông tin cá nhân */}
                <div className="rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm sm:p-6">
                  <SectionTitle
                    title="Thông tin cá nhân"
                    description="Thông tin người đại diện quản lý tài khoản tuyển dụng."
                  />

                  {editing && (
                    <p className="mb-4 rounded-lg bg-amber-50 p-3 text-xs text-amber-700">
                      Chế độ chỉnh sửa giao diện: chưa lưu dữ liệu lên máy chủ vì chưa có API cập nhật hồ sơ được xác định.
                    </p>
                  )}

                  <div className="grid gap-5 sm:grid-cols-2">
                    <Field label="HỌ VÀ TÊN" value={name} />
                    <Field label="EMAIL" value={email} />
                    <Field label="SỐ ĐIỆN THOẠI" value={user?.phone} />
                    <Field
                      label="CHỨC VỤ"
                      value={user?.position || user?.job_title}
                    />
                    <Field label="TÊN ĐĂNG NHẬP" value={user?.username} />
                    <Field label="VAI TRÒ" value="Nhà tuyển dụng" />
                  </div>
                </div>
              </div>
            )}

            {/* TAB 2: CHI TIẾT CÔNG TY */}
            {activeTab === 'company' && (
              <div className="rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm sm:p-6">
                <SectionTitle
                  title="Chi tiết công ty"
                  description="Thông tin doanh nghiệp được sử dụng trên hồ sơ tuyển dụng."
                />

                <div className="mb-6 flex items-center gap-4 rounded-xl bg-[#F7FBF4] p-4">
                  <div className="flex h-14 w-14 items-center justify-center rounded-xl bg-[#E6FADD] text-xl font-extrabold text-[#1E5631]">
                    {companyName.charAt(0)}
                  </div>

                  <div>
                    <p className="font-extrabold">{companyName}</p>
                    <p className="mt-1 text-xs text-gray-500">
                      Hồ sơ doanh nghiệp
                    </p>
                  </div>
                </div>

                <div className="grid gap-6 sm:grid-cols-2">
                  <Field label="TÊN CÔNG TY" value={companyName} />

                  <Field
                    label="LĨNH VỰC HOẠT ĐỘNG"
                    value={user?.company?.industry || user?.industry}
                  />

                  <Field
                    label="QUY MÔ NHÂN SỰ"
                    value={user?.company?.size || user?.company_size}
                  />

                  <Field
                    label="MÃ SỐ THUẾ"
                    value={user?.company?.tax_code || user?.tax_code}
                  />

                  <Field
                    label="ĐỊA CHỈ"
                    value={user?.company?.address || user?.company_address}
                  />

                  <Field
                    label="WEBSITE"
                    value={user?.company?.website || user?.website}
                  />

                  <div className="sm:col-span-2">
                    <Field
                      label="GIỚI THIỆU CÔNG TY"
                      value={
                        user?.company?.description ||
                        user?.company_description
                      }
                    />
                  </div>
                </div>

                <p className="mt-6 rounded-xl bg-[#F7FBF4] p-3 text-xs leading-5 text-gray-500">
                  Một số trường có thể hiển thị “Chưa cập nhật” nếu API hồ sơ hiện tại chưa trả về dữ liệu doanh nghiệp.
                </p>
              </div>
            )}

            {/* TAB 3: CÀI ĐẶT */}
            {activeTab === 'settings' && (
              <div className="space-y-5">
                <div className="rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm sm:p-6">
                  <SectionTitle
                    title="Cài đặt thông báo"
                    description="Chọn loại thông báo bạn muốn nhận trên tài khoản."
                  />

                  {[
                    {
                      id: 'email',
                      label: 'Thông báo qua email',
                      desc: 'Nhận cập nhật quan trọng về tài khoản qua email.',
                    },
                    {
                      id: 'job',
                      label: 'Trạng thái tin tuyển dụng',
                      desc: 'Thông báo khi tin được duyệt, từ chối hoặc sắp hết hạn.',
                    },
                    {
                      id: 'candidate',
                      label: 'Ứng viên mới',
                      desc: 'Nhận thông báo khi có ứng viên phù hợp.',
                    },
                    {
                      id: 'marketing',
                      label: 'Tin tức và ưu đãi từ CView',
                      desc: 'Nhận thông tin sản phẩm và chương trình mới.',
                    },
                  ].map((item) => (
                    <label
                      key={item.id}
                      className="flex cursor-pointer items-center justify-between gap-4 border-t border-gray-100 py-4 first:border-0"
                    >
                      <span>
                        <span className="block text-sm font-bold">
                          {item.label}
                        </span>

                        <span className="mt-1 block text-xs text-gray-500">
                          {item.desc}
                        </span>
                      </span>

                      <input
                        type="checkbox"
                        checked={settings[item.id]}
                        onChange={(event) =>
                          setSettings((prev) => ({
                            ...prev,
                            [item.id]: event.target.checked,
                          }))
                        }
                        className="h-4 w-4 accent-[#1E5631]"
                      />
                    </label>
                  ))}
                </div>

                <div className="rounded-2xl border border-[#1E5631]/10 bg-white p-5 shadow-sm sm:p-6">
                  <SectionTitle
                    title="Bảo mật tài khoản"
                    description="Các thiết lập bảo vệ quyền truy cập."
                  />

                  <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                    <div>
                      <p className="text-sm font-bold">Mật khẩu</p>
                      <p className="mt-1 text-xs text-gray-500">
                        Thay đổi mật khẩu định kỳ để bảo vệ tài khoản.
                      </p>
                    </div>

                    <button
                      type="button"
                      disabled
                      className="rounded-xl border border-gray-200 px-4 py-2.5 text-xs font-bold text-gray-400"
                    >
                      Đổi mật khẩu · Chưa hỗ trợ
                    </button>
                  </div>
                </div>

                <p className="text-[10px] text-gray-400">
                  Các tùy chọn đang hiển thị ở chế độ xem trước giao diện.
                </p>
              </div>
            )}
          </section>
        </div>
      </div>
    </main>
  )
}