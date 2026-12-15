import { useEffect, useState } from 'react'
import { getIncidentSeverityLabel, getIncidentStatusLabel, getServiceLabel } from '../../utils/statusLabels'

export default function IncidentDetailModal({
  incident,
  onClose,
  onResolve,
  isUsingMockData = false,
}) {
  const [copied, setCopied] = useState(false)
  const [copyError, setCopyError] = useState('')

  useEffect(() => {
    if (!incident) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [incident, onClose])

  useEffect(() => {
    if (!copied) return undefined
    const timer = setTimeout(() => setCopied(false), 2500)
    return () => clearTimeout(timer)
  }, [copied])

  if (!incident) return null

  const trace = incident.stackTrace || incident.stack_trace || 'Không có stack trace.'
  const service = getServiceLabel(incident.service || incident.service_name)
  const errorCode = incident.errorCode || incident.error_code || 'Chưa xác định'
  const traceId = incident.traceId || incident.trace_id || 'Chưa có'
  const requestId = incident.requestId || incident.request_id
  const severity = getIncidentSeverityLabel(incident.severity)
  const timestamp = incident.occurred_at || incident.created_at
  const parsedTimestamp = timestamp ? new Date(timestamp) : null
  const occurredAt = incident.date && incident.time
    ? `${incident.date} · ${incident.time} (UTC+7)`
    : parsedTimestamp && !Number.isNaN(parsedTimestamp.getTime())
      ? parsedTimestamp.toLocaleString('vi-VN')
      : 'Chưa có dữ liệu thời gian'
  const formattedTraceBlock = `${trace}

Dịch vụ: ${service}
Mã lỗi: ${errorCode}
Mức độ: ${severity}
Mã theo dõi: ${traceId}`

  const handleCopyTrace = async () => {
    try {
      await navigator.clipboard.writeText(formattedTraceBlock)
      setCopied(true)
      setCopyError('')
    } catch {
      setCopied(false)
      setCopyError('Không thể sao chép tự động. Hãy chọn và sao chép nội dung stack trace thủ công.')
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-cview-dark/45 p-4 backdrop-blur-xs">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="incident-detail-title"
        className="my-auto max-h-[calc(100vh-2rem)] w-full max-w-2xl overflow-y-auto rounded-3xl bg-white p-6 shadow-2xl sm:p-8"
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4">
          <h2
            id="incident-detail-title"
            className="break-all font-mono text-2xl font-extrabold tracking-tight text-cview-accent"
          >
            {errorCode}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="shrink-0 rounded-full bg-amber-50 px-4 py-1.5 text-xs font-bold text-cview-dark transition hover:bg-amber-100"
          >
            Đóng ✕
          </button>
        </div>

        {/* Khối thông tin phân hệ & mã theo dõi */}
        <div className="mt-5 rounded-2xl border border-amber-200/70 bg-amber-50/70 p-4 text-xs">
          <div className="font-extrabold text-cview-dark">Phân hệ: {service}</div>
          <div className="mt-1 text-cview-dark/75">
            Thời điểm: {occurredAt}
          </div>
          <div className="mt-1 font-mono text-[11px] text-cview-dark/55">
            Mã theo dõi: {traceId}{requestId ? ` · Mã yêu cầu: ${requestId}` : ''}
          </div>
        </div>

        {/* Khối cảnh báo thông báo lỗi */}
        <div className="mt-3 rounded-2xl border border-cview-accent/20 bg-cview-accent/10 p-4 text-xs">
          <div className="font-extrabold text-cview-accent">{incident.message || 'Không có mô tả sự cố.'}</div>
          {incident.technicalSummary && (
            <div className="mt-1 font-mono text-[11px] text-cview-accent/85">{incident.technicalSummary}</div>
          )}
        </div>

        {/* Khối stack trace nền tối */}
        <div className="mt-5">
          <div className="mb-2 text-xs font-extrabold text-cview-dark">
            Stack trace · Rà soát thông tin nhạy cảm trước khi chia sẻ
          </div>
          <pre className="max-h-60 overflow-x-auto rounded-2xl bg-cview-dark p-4 font-mono text-xs leading-relaxed text-emerald-300">
            {formattedTraceBlock}
          </pre>
          {copyError && <p role="alert" className="mt-2 text-xs font-semibold text-cview-accent">{copyError}</p>}
        </div>

        {/* Ngữ cảnh xử lý */}
        <div className="mt-4 rounded-2xl border border-cview-primary/15 bg-cview-mint/45 p-4 text-xs">
          <div className="font-extrabold text-cview-dark">Ngữ cảnh xử lý</div>
          <div className="mt-1 text-cview-dark/75">{incident.context || 'Chưa có ngữ cảnh xử lý.'}</div>
          <div className="mt-1 text-[11px] font-semibold text-cview-dark/60">
            Trạng thái: {getIncidentStatusLabel(incident.resolved ? 'RESOLVED' : 'OPEN')}
          </div>
        </div>

        {/* Cụm nút hành động cuối */}
        <div className="mt-6 flex flex-col gap-3 sm:flex-row">
          <button
            type="button"
            onClick={onClose}
            className="flex-1 rounded-full bg-amber-50 px-5 py-3 text-xs font-bold text-cview-dark transition hover:bg-amber-100"
          >
            Quay lại nhật ký
          </button>
          {!incident.resolved && onResolve && (
            <button
              type="button"
              onClick={() => onResolve(incident.id || incident.incident_id)}
              className="flex-1 rounded-full bg-cview-mint px-5 py-3 text-xs font-bold text-cview-primary transition hover:bg-cview-primary/15"
            >
              {isUsingMockData ? 'Mô phỏng xử lý sự cố' : 'Đánh dấu đã xử lý'}
            </button>
          )}
          <button
            type="button"
            onClick={handleCopyTrace}
            className="flex-1 rounded-full bg-cview-dark px-5 py-3 text-xs font-bold text-white transition hover:bg-cview-dark/90"
          >
            {copied ? '✓ Đã sao chép stack trace' : 'Sao chép stack trace'}
          </button>
        </div>
      </div>
    </div>
  )
}