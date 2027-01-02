import { useCallback, useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'

export function useAppliedJobs() {
  const { isAuthenticated, user } = useAuth()
  const isCandidate = Boolean(
    isAuthenticated &&
      Array.isArray(user?.roles) &&
      user.roles.includes('CANDIDATE')
  )

  const [appliedIds, setAppliedIds] = useState(() => new Set())

  const refreshAppliedJobs = useCallback(async () => {
    if (!isCandidate) {
      setAppliedIds(new Set())
      return
    }
    try {
      const res = await apiRequest('/candidate/applied-jobs')
      const ids = Array.isArray(res?.job_ids) ? res.job_ids : []
      setAppliedIds(new Set(ids.map((id) => String(id))))
    } catch {
      // Bỏ qua nếu chưa tải được danh sách đã ứng tuyển
    }
  }, [isCandidate])

  useEffect(() => {
    const timer = setTimeout(() => {
      refreshAppliedJobs()
    }, 0)
    return () => clearTimeout(timer)
  }, [refreshAppliedJobs])

  const isApplied = useCallback(
    (jobId) => (jobId ? appliedIds.has(String(jobId)) : false),
    [appliedIds]
  )

  const markApplied = useCallback((jobId) => {
    if (!jobId) return
    setAppliedIds((prev) => {
      const next = new Set(prev)
      next.add(String(jobId))
      return next
    })
  }, [])

  return {
    isCandidate,
    isApplied,
    markApplied,
    refreshAppliedJobs,
  }
}
