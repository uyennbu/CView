import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiRequest } from '../../services/api'
import { getMyCandidateProfile } from '../../services/candidateService'
import { listMyResumes, uploadResume } from '../../services/resumeService'

export default function ApplyJobModal({ job, onClose, onSuccess }) {
  const [resumes, setResumes] = useState([])
  const [profile, setProfile] = useState(null)
  const [loadingInit, setLoadingInit] = useState(true)
  const [mode, setMode] = useState('existing') // 'existing' | 'upload'
  const [selectedResumeId, setSelectedResumeId] = useState('')
  const [newFile, setNewFile] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([
      listMyResumes({ page: 1, limit: 20 }),
      getMyCandidateProfile().catch(() => null),
    ])
      .then(([resumesRes, prof]) => {
        if (!active) return
        const items = Array.isArray(resumesRes?.items) ? resumesRes.items : []
        setResumes(items)
        setProfile(prof)
        if (items.length > 0) {
          setSelectedResumeId(String(items[0].resume_id))
          setMode('existing')
        } else {
          setMode('upload')
        }
      })
      .catch(() => {
        if (!active) return
        setErrorMsg('Không thể tải danh sách CV của bạn.')
      })
      .finally(() => {
        if (!active) return
        setLoadingInit(false)
      })
    return () => {
      active = false
    }
  }, [job?.id])

  if (!job) return null

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (submitting) return
    setErrorMsg('')

    try {
      setSubmitting(true)
      let targetResumeId = selectedResumeId

      if (mode === 'upload') {
        if (!newFile) {
          setErrorMsg('Vui lòng chọn file CV (PDF) để tải lên.')
          setSubmitting(false)
          return
        }
        if (newFile.size > 10 * 1024 * 1024) {
          setErrorMsg('File CV không được vượt quá 10MB.')
          setSubmitting(false)
          return
        }
        const uploaded = await uploadResume(newFile, newFile.name.replace(/\.pdf$/i, ''))
        targetResumeId = uploaded?.resume?.resume_id || uploaded?.resume_id
      }

      if (!targetResumeId) {
        setErrorMsg('Vui lòng chọn hoặc tải lên một CV để ứng tuyển.')
        setSubmitting(false)
        return
      }

      await apiRequest(`/jobs/${job.id}/apply?resume_id=${encodeURIComponent(targetResumeId)}`, {
        method: 'POST',
      })
      onSuccess?.(job.id)
      onClose?.()
    } catch (err) {
      setErrorMsg(err?.message || 'Không thể nộp đơn ứng tuyển lúc này.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 backdrop-blur-xs">
      <div className="w-full max-w-lg rounded-2xl border border-gray-100 bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between border-b border-gray-100 pb-4">
          <div>
            <span className="text-xs font-semibold text-[#1E5631]">Ứng tuyển công việc</span>
            <h3 className="mt-0.5 text-lg font-bold text-[#1A241E]">{job.title}</h3>
            {job.company && <p className="text-xs text-gray-500">{job.company}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-gray-400 hover:bg-gray-100 hover:text-gray-600 cursor-pointer"
            aria-label="Đóng hộp thoại ứng tuyển"
          >
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          {/* Thông tin hồ sơ sẽ gửi kèm */}
          <div className="rounded-xl border border-[#1E5631]/15 bg-[#F4FAF6] p-3 text-xs">
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold text-[#1E5631]">Hồ sơ đính kèm tự động</span>
              <Link
                to="/candidate/account"
                target="_blank"
                rel="noopener noreferrer"
                className="font-semibold text-[#1E5631] underline"
              >
                Xem hồ sơ của tôi
              </Link>
            </div>
            {profile ? (
              <p className="mt-1 text-gray-700">
                <span className="font-semibold">{profile.full_name}</span>
                {profile.current_job_title ? ` · ${profile.current_job_title}` : ''}
                {profile.email ? ` · ${profile.email}` : ''}
              </p>
            ) : (
              <p className="mt-1 text-gray-600">
                Hệ thống sẽ tự động gửi kèm liên kết hồ sơ ứng viên của bạn cho nhà tuyển dụng.
              </p>
            )}
          </div>

          {loadingInit ? (
            <div className="py-6 text-center text-xs text-gray-500">Đang tải danh sách CV...</div>
          ) : (
            <div className="space-y-3">
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={resumes.length === 0}
                  onClick={() => setMode('existing')}
                  className={`flex-1 rounded-xl border px-3 py-2 text-xs font-semibold transition cursor-pointer disabled:opacity-45 ${
                    mode === 'existing'
                      ? 'border-[#1E5631] bg-[#E6FADD] text-[#1E5631]'
                      : 'border-gray-200 bg-white text-gray-600 hover:bg-gray-50'
                  }`}
                >
                  Chọn CV đã tải lên ({resumes.length})
                </button>
                <button
                  type="button"
                  onClick={() => setMode('upload')}
                  className={`flex-1 rounded-xl border px-3 py-2 text-xs font-semibold transition cursor-pointer ${
                    mode === 'upload'
                      ? 'border-[#1E5631] bg-[#E6FADD] text-[#1E5631]'
                      : 'border-gray-200 bg-white text-gray-600 hover:bg-gray-50'
                  }`}
                >
                  Tải lên CV mới (PDF)
                </button>
              </div>

              {mode === 'existing' && resumes.length > 0 && (
                <div className="max-h-44 space-y-2 overflow-y-auto pr-1">
                  {resumes.map((cv, idx) => {
                    const idStr = String(cv.resume_id)
                    return (
                      <label
                        key={idStr}
                        className={`flex cursor-pointer items-center justify-between gap-3 rounded-xl border px-3.5 py-2.5 text-xs transition ${
                          selectedResumeId === idStr
                            ? 'border-[#1E5631] bg-[#F4FAF6]'
                            : 'border-gray-200 bg-white hover:bg-gray-50'
                        }`}
                      >
                        <div className="flex items-center gap-2.5 min-w-0">
                          <input
                            type="radio"
                            name="selectedResume"
                            value={idStr}
                            checked={selectedResumeId === idStr}
                            onChange={() => setSelectedResumeId(idStr)}
                            className="accent-[#1E5631]"
                          />
                          <span className="truncate font-semibold text-[#1A241E]">
                            {cv.title || 'CV ứng viên'}
                          </span>
                        </div>
                        {idx === 0 && (
                          <span className="shrink-0 rounded-full bg-[#1E5631] px-2 py-0.5 text-[10px] font-bold text-white">
                            Mới nhất (Mặc định)
                          </span>
                        )}
                      </label>
                    )
                  })}
                </div>
              )}

              {mode === 'upload' && (
                <div className="rounded-xl border border-dashed border-[#1E5631]/40 bg-[#F8FCF9] p-4 text-center">
                  <input
                    type="file"
                    accept=".pdf,application/pdf"
                    onChange={(e) => setNewFile(e.target.files?.[0] || null)}
                    className="block w-full text-xs text-gray-600 file:mr-3 file:rounded-full file:border-0 file:bg-[#1E5631] file:px-4 file:py-1.5 file:text-xs file:font-semibold file:text-white hover:file:bg-[#174426] cursor-pointer"
                  />
                  <p className="mt-2 text-[11px] text-gray-500">
                    Hỗ trợ định dạng PDF, tối đa 10MB.
                  </p>
                </div>
              )}
            </div>
          )}

          {errorMsg && (
            <div role="alert" className="rounded-xl bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-600">
              {errorMsg}
            </div>
          )}

          <div className="flex justify-end gap-2.5 border-t border-gray-100 pt-4">
            <button
              type="button"
              onClick={onClose}
              disabled={submitting}
              className="rounded-full border border-gray-200 bg-white px-5 py-2 text-xs font-semibold text-gray-700 hover:bg-gray-50 cursor-pointer"
            >
              Hủy
            </button>
            <button
              type="submit"
              disabled={submitting || loadingInit}
              className="rounded-full bg-[#1E5631] px-6 py-2 text-xs font-bold text-white transition hover:bg-[#174426] disabled:opacity-50 cursor-pointer"
            >
              {submitting ? 'Đang gửi hồ sơ...' : 'Xác nhận ứng tuyển'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
