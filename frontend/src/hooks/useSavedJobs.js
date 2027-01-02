import { useCallback, useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { getMySavedJobs, saveJob, unsaveJob } from '../services/candidateService'

export function useSavedJobs() {
  const { isAuthenticated, user } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const isCandidate = Boolean(isAuthenticated && user?.roles?.includes('CANDIDATE'))
  const [savedIds, setSavedIds] = useState(() => new Set())
  const [pendingIds, setPendingIds] = useState(() => new Set())
  const [saveError, setSaveError] = useState('')

  useEffect(() => {
    if (!isCandidate) return undefined

    let isMounted = true
    getMySavedJobs({ page: 1, limit: 100 })
      .then((res) => {
        if (!isMounted) return
        const ids = new Set(
          (res?.items || [])
            .map((item) => item?.job_post_id || item?.job_id)
            .filter(Boolean)
            .map(String)
        )
        setSavedIds(ids)
      })
      .catch(() => {
        // Bỏ qua nếu không tải được danh sách đã lưu ban đầu
      })

    return () => {
      isMounted = false
    }
  }, [isCandidate])

  const isSaved = useCallback(
    (jobId) => isCandidate && Boolean(jobId && savedIds.has(String(jobId))),
    [isCandidate, savedIds]
  )

  const isSaving = useCallback(
    (jobId) => Boolean(jobId && pendingIds.has(String(jobId))),
    [pendingIds]
  )

  const toggleSave = useCallback(
    async (jobId) => {
      if (!jobId) return
      const key = String(jobId)
      if (!isAuthenticated) {
        navigate('/login', { state: { from: location.pathname + location.search } })
        return
      }
      if (!isCandidate) {
        setSaveError('Chỉ tài khoản Ứng viên mới có thể lưu việc làm.')
        return
      }
      if (pendingIds.has(key)) return

      setSaveError('')
      setPendingIds((prev) => new Set(prev).add(key))
      const currentlySaved = savedIds.has(key)

      try {
        if (currentlySaved) {
          await unsaveJob(key)
          setSavedIds((prev) => {
            const next = new Set(prev)
            next.delete(key)
            return next
          })
        } else {
          await saveJob(key)
          setSavedIds((prev) => new Set(prev).add(key))
        }
      } catch (err) {
        if (!err?.isSessionExpired) {
          setSaveError(err?.message || 'Không thể cập nhật trạng thái lưu việc làm.')
        }
      } finally {
        setPendingIds((prev) => {
          const next = new Set(prev)
          next.delete(key)
          return next
        })
      }
    },
    [isAuthenticated, isCandidate, navigate, location.pathname, location.search, pendingIds, savedIds]
  )

  return {
    isSaved,
    isSaving,
    toggleSave,
    saveError,
    clearSaveError: () => setSaveError(''),
  }
}
