export function JobSkillsSection({
  formData,
  setFormData,
  skillsCatalog,
  onAddSkill,
  onRemoveSkill,
}) {
  return (
    <section className="space-y-3">
      <div className="border-b border-gray-100 pb-3">
        <h2 className="text-base font-bold text-[#1A241E]">3. Kỹ năng</h2>
        <p className="mt-0.5 text-xs text-gray-400">
          Phân loại kỹ năng bắt buộc và kỹ năng ưu tiên cho vị trí tuyển dụng.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-gray-200 bg-white p-2.5 focus-within:border-[#059669]">
        <select
          value={formData.newSkillType}
          onChange={(e) =>
            setFormData({ ...formData, newSkillType: e.target.value })
          }
          className="rounded-lg border border-gray-200 bg-gray-50 px-3 py-1.5 text-xs font-semibold text-gray-700 outline-none"
        >
          <option value="MANDATORY">Bắt buộc</option>
          <option value="PREFERRED">Ưu tiên</option>
        </select>

        <input
          type="text"
          list="recruiter-skills-catalog"
          value={formData.newSkillInput}
          onChange={(e) =>
            setFormData({ ...formData, newSkillInput: e.target.value })
          }
          onKeyDown={onAddSkill}
          placeholder="Nhập kỹ năng trong danh mục và nhấn Enter..."
          className="min-w-[180px] flex-1 border-none bg-transparent px-2 py-1 text-sm text-gray-800 placeholder-gray-400 focus:outline-none"
        />
        <datalist id="recruiter-skills-catalog">
          {skillsCatalog.map((s) => {
            const name = s.skill_name || s.name
            return name ? <option key={name} value={name} /> : null
          })}
        </datalist>

        <button
          type="button"
          onClick={onAddSkill}
          className="rounded-lg bg-[#E6FADD] px-3.5 py-1.5 text-xs font-bold text-[#1E5631] transition hover:bg-[#d4f5c4]"
        >
          + Thêm kỹ năng
        </button>
      </div>

      {formData.selectedSkills.length > 0 && (
        <div className="flex flex-wrap gap-2 pt-1">
          {formData.selectedSkills.map((skill) => (
            <span
              key={skill.name}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-bold ${
                skill.requirementType === 'MANDATORY'
                  ? 'border-[#4CAF50]/30 bg-[#E6FADD] text-[#1E5631]'
                  : 'border-amber-200 bg-amber-50 text-amber-800'
              }`}
            >
              <span>{skill.name}</span>
              <span className="text-[10px] font-medium opacity-75">
                ({skill.requirementType === 'MANDATORY' ? 'Bắt buộc' : 'Ưu tiên'})
              </span>
              <button
                type="button"
                onClick={() => onRemoveSkill(skill.name)}
                className="ml-0.5 cursor-pointer transition hover:text-red-600"
              >
                ×
              </button>
            </span>
          ))}
        </div>
      )}
    </section>
  )
}

export function JobCertificatesSection({
  certificates,
  certificatesCatalog,
  inputClass,
  onCertChange,
  onAddRow,
  onRemoveRow,
}) {
  return (
    <section className="space-y-3">
      <div className="border-b border-gray-100 pb-3">
        <h2 className="text-base font-bold text-[#1A241E]">4. Chứng chỉ</h2>
        <p className="mt-0.5 text-xs text-gray-400">
          Nhập tên chứng chỉ và điểm/mức yêu cầu (nếu có, VD: IELTS 6.5, TOEIC 750).
        </p>
      </div>

      <div className="space-y-3">
        {certificates.map((cert, index) => (
          <div
            key={index}
            className="grid grid-cols-1 items-end gap-3 sm:grid-cols-12"
          >
            <div className="sm:col-span-5">
              <label className="mb-1 block text-xs font-semibold text-gray-600">
                Tên chứng chỉ
              </label>
              <input
                type="text"
                list="recruiter-certificates-catalog"
                value={cert.name}
                onChange={(e) => onCertChange(index, 'name', e.target.value)}
                placeholder="VD: IELTS, TOEIC, ISTQB..."
                className={inputClass}
              />
            </div>

            <div className="sm:col-span-3">
              <label className="mb-1 block text-xs font-semibold text-gray-600">
                Điểm / Mức độ
              </label>
              <input
                type="text"
                value={cert.score}
                onChange={(e) => onCertChange(index, 'score', e.target.value)}
                placeholder="VD: 6.5, 750..."
                className={inputClass}
              />
            </div>

            <div className="flex items-center justify-between gap-2 pb-1 sm:col-span-4">
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-gray-600">
                <input
                  type="checkbox"
                  checked={cert.isMandatory}
                  onChange={(e) =>
                    onCertChange(index, 'isMandatory', e.target.checked)
                  }
                  className="h-4 w-4 rounded accent-[#059669]"
                />
                <span>Bắt buộc</span>
              </label>

              <button
                type="button"
                onClick={() => onRemoveRow(index)}
                className="rounded-xl border border-gray-200 px-3 py-2.5 text-xs font-semibold text-gray-500 transition hover:border-red-200 hover:bg-red-50 hover:text-red-600"
              >
                Xóa
              </button>
            </div>
          </div>
        ))}
        <datalist id="recruiter-certificates-catalog">
          {certificatesCatalog.map((c) => {
            const name = c.certificate_name || c.name
            return name ? <option key={name} value={name} /> : null
          })}
        </datalist>
      </div>

      <button
        type="button"
        onClick={onAddRow}
        className="rounded-xl border border-dashed border-[#059669]/50 bg-[#E6FADD]/40 px-4 py-2 text-xs font-bold text-[#1E5631] transition hover:bg-[#E6FADD]"
      >
        + Thêm chứng chỉ
      </button>
    </section>
  )
}
