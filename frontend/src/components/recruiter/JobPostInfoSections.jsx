import {
  EDUCATION_LEVELS,
  JOB_TYPES,
  WORKPLACE_TYPES,
} from './jobPostConstants'

export function JobGeneralInfoSection({
  formData,
  setFormData,
  domainsCatalog,
  inputClass,
}) {
  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between border-b border-gray-100 pb-3">
        <h2 className="text-base font-bold text-[#1A241E]">1. Thông tin chung</h2>
        <span className="text-xs font-medium text-gray-400">* Bắt buộc</span>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label className="mb-1.5 block text-xs font-bold text-gray-700">
            Tiêu đề công việc <span className="text-[#059669]">*</span>
          </label>
          <input
            type="text"
            required
            value={formData.title}
            onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            placeholder="VD: Nhân viên Tester (Automation & Manual)"
            className={inputClass}
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-bold text-gray-700">
            Vị trí chuyên môn <span className="text-[#059669]">*</span>
          </label>
          <input
            type="text"
            required
            value={formData.position}
            onChange={(e) => setFormData({ ...formData, position: e.target.value })}
            placeholder="VD: Software Tester"
            className={inputClass}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div>
          <label className="mb-1.5 block text-xs font-bold text-gray-700">
            Lĩnh vực / Ngành nghề <span className="text-[#059669]">*</span>
          </label>
          <select
            required
            value={formData.domainId}
            onChange={(e) => setFormData({ ...formData, domainId: e.target.value })}
            className={inputClass}
          >
            <option value="">Chọn ngành nghề</option>
            {domainsCatalog.map((d, idx) => {
              const id = d.domain_id ?? d.id ?? idx + 1
              const name = d.domain_name ?? d.name ?? d.title ?? 'Ngành nghề'
              return (
                <option key={id} value={id}>
                  {name}
                </option>
              )
            })}
          </select>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-bold text-gray-700">
            Hình thức làm việc <span className="text-[#059669]">*</span>
          </label>
          <select
            value={formData.jobType}
            onChange={(e) => setFormData({ ...formData, jobType: e.target.value })}
            className={inputClass}
          >
            {JOB_TYPES.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-bold text-gray-700">
            Môi trường làm việc <span className="text-[#059669]">*</span>
          </label>
          <select
            value={formData.workplaceType}
            onChange={(e) =>
              setFormData({ ...formData, workplaceType: e.target.value })
            }
            className={inputClass}
          >
            {WORKPLACE_TYPES.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div>
          <label className="mb-1.5 block text-xs font-bold text-gray-700">
            Kinh nghiệm tối thiểu (năm)
          </label>
          <input
            type="number"
            min="0"
            max="50"
            step="0.5"
            value={formData.experienceYearsMin}
            onChange={(e) =>
              setFormData({ ...formData, experienceYearsMin: e.target.value })
            }
            placeholder="VD: 2"
            className={inputClass}
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-bold text-gray-700">
            Trình độ học vấn
          </label>
          <select
            value={formData.requiredEducation}
            onChange={(e) =>
              setFormData({ ...formData, requiredEducation: e.target.value })
            }
            className={inputClass}
          >
            {EDUCATION_LEVELS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-bold text-gray-700">
            Hạn nộp hồ sơ <span className="text-[#059669]">*</span>
          </label>
          <input
            type="date"
            required
            value={formData.deadline}
            onChange={(e) => setFormData({ ...formData, deadline: e.target.value })}
            className={inputClass}
          />
        </div>
      </div>
    </section>
  )
}

export function JobLocationSalarySection({ formData, setFormData, inputClass }) {
  return (
    <section className="space-y-4">
      <h2 className="border-b border-gray-100 pb-3 text-base font-bold text-[#1A241E]">
        2. Địa điểm & Mức lương
      </h2>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div>
          <label className="mb-1.5 block text-xs font-bold text-gray-700">
            Tỉnh / Thành phố <span className="text-[#059669]">*</span>
          </label>
          <select
            required
            value={formData.city}
            onChange={(e) => setFormData({ ...formData, city: e.target.value })}
            className={inputClass}
          >
            <option value="">Chọn tỉnh / thành phố</option>
            <option value="Hà Nội">Hà Nội</option>
            <option value="TP. Hồ Chí Minh">TP. Hồ Chí Minh</option>
            <option value="Đà Nẵng">Đà Nẵng</option>
            <option value="Cần Thơ">Cần Thơ</option>
            <option value="Hải Phòng">Hải Phòng</option>
            <option value="Toàn quốc">Toàn quốc</option>
          </select>
        </div>

        <div className="sm:col-span-2">
          <label className="mb-1.5 block text-xs font-bold text-gray-700">
            Địa chỉ làm việc chi tiết
          </label>
          <input
            type="text"
            value={formData.streetAddress}
            onChange={(e) =>
              setFormData({ ...formData, streetAddress: e.target.value })
            }
            placeholder="VD: Số 3/3 Duy Tân, Phường Cầu Giấy"
            className={inputClass}
          />
        </div>
      </div>

      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label className="text-xs font-bold text-gray-700">
            Mức lương hàng tháng (VNĐ)
          </label>
          <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-gray-600">
            <input
              type="checkbox"
              checked={formData.isSalaryNegotiable}
              onChange={(e) =>
                setFormData({ ...formData, isSalaryNegotiable: e.target.checked })
              }
              className="h-4 w-4 rounded accent-[#059669]"
            />
            <span>Mức lương thỏa thuận</span>
          </label>
        </div>

        {!formData.isSalaryNegotiable && (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="relative">
              <input
                type="number"
                required
                min="0"
                step="500000"
                value={formData.salaryMin}
                onChange={(e) =>
                  setFormData({ ...formData, salaryMin: e.target.value })
                }
                placeholder="Lương tối thiểu (VD: 12000000)"
                className={`${inputClass} pr-14`}
              />
              <span className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-4 text-xs font-semibold text-gray-400">
                VNĐ
              </span>
            </div>

            <div className="relative">
              <input
                type="number"
                required
                min="0"
                step="500000"
                value={formData.salaryMax}
                onChange={(e) =>
                  setFormData({ ...formData, salaryMax: e.target.value })
                }
                placeholder="Lương tối đa (VD: 20000000)"
                className={`${inputClass} pr-14`}
              />
              <span className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-4 text-xs font-semibold text-gray-400">
                VNĐ
              </span>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}

export function JobDescriptionSection({ formData, setFormData, inputClass }) {
  return (
    <section className="space-y-4">
      <h2 className="border-b border-gray-100 pb-3 text-base font-bold text-[#1A241E]">
        5. Mô tả, Yêu cầu & Quyền lợi
      </h2>

      <div>
        <label className="mb-1.5 block text-xs font-bold text-gray-700">
          Mô tả công việc <span className="text-[#059669]">*</span>
        </label>
        <textarea
          required
          rows={4}
          value={formData.description}
          onChange={(e) => setFormData({ ...formData, description: e.target.value })}
          placeholder="Nghiên cứu và phân tích yêu cầu sản phẩm, viết Test Case, thực hiện kiểm thử..."
          className={inputClass}
        />
      </div>

      <div>
        <label className="mb-1.5 block text-xs font-bold text-gray-700">
          Yêu cầu ứng viên <span className="text-[#059669]">*</span>
        </label>
        <textarea
          required
          rows={4}
          value={formData.requirements}
          onChange={(e) =>
            setFormData({ ...formData, requirements: e.target.value })
          }
          placeholder="Trình độ chuyên môn, kinh nghiệm, kỹ năng phân tích, truy vấn SQL..."
          className={inputClass}
        />
      </div>

      <div>
        <label className="mb-1.5 block text-xs font-bold text-gray-700">
          Quyền lợi & Chế độ đãi ngộ
        </label>
        <textarea
          rows={4}
          value={formData.benefits}
          onChange={(e) => setFormData({ ...formData, benefits: e.target.value })}
          placeholder="Lương thưởng, xét tăng lương, bảo hiểm, giờ làm việc, nghỉ phép..."
          className={inputClass}
        />
      </div>
    </section>
  )
}
