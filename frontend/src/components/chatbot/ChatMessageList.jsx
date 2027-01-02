import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import ChatQuickReplies from './ChatQuickReplies'

function formatChatContent(text) {
  if (!text) return ''
  return text
    .replace(/^\s*#{1,6}\s+/gm, '')
    .replace(/^\s*[-*]\s+/gm, '• ')
    .replace(/\*\*(.+?)\*\*/g, '$1')
    .replace(/__(.+?)__/g, '$1')
    .replace(/(^|[^\w*])\*([^*\n]+)\*(?!\w)/g, '$1$2')
    .replace(/`/g, '')
    .trim()
}

function formatTime(isoString) {
  if (!isoString) return ''
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleTimeString('vi-VN', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

function BotAvatar() {
  return (
    <div
      aria-hidden="true"
      className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-[#1E5631]/15 bg-[#E6FADD] text-[#1E5631]"
    >
      <svg
        className="h-4 w-4"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="M12 8V4H8" />
        <rect width="16" height="12" x="4" y="8" rx="2" />
        <path d="M2 14h2" />
        <path d="M20 14h2" />
        <path d="M15 13v2" />
        <path d="M9 13v2" />
      </svg>
    </div>
  )
}

function JobSuggestionCard({ job, onViewJobDetail }) {
  return (
    <div className="rounded-2xl border border-[#1E5631]/15 bg-[#FFFFF8] p-3 transition hover:border-[#1E5631]/30">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate text-xs font-bold text-[#1A241E]">{job.title}</p>
          <p className="mt-0.5 truncate text-[11px] text-gray-500">{job.company}</p>
        </div>
        {job.matchScore != null && (
          <span className="shrink-0 rounded-full bg-[#E6FADD] px-2 py-0.5 text-[10px] font-bold text-[#1E5631]">
            Phù hợp {job.matchScore}%
          </span>
        )}
      </div>

      <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-gray-600">
        <span>{job.location}</span>
        {job.salary && (
          <span className="font-semibold text-[#1E5631]">{job.salary}</span>
        )}
      </div>

      <div className="mt-2.5 flex justify-end">
        {job?.id ? (
          <button
            type="button"
            onClick={() => onViewJobDetail?.(job.id)}
            className="inline-flex items-center rounded-full bg-[#1E5631] px-3 py-1 text-[11px] font-semibold text-white transition hover:bg-[#174426] cursor-pointer"
          >
            Xem chi tiết
          </button>
        ) : (
          <Link
            to={job.url || '/jobs'}
            style={{ color: '#FFFFFF' }}
            className="inline-flex items-center rounded-full bg-[#1E5631] px-3 py-1 text-[11px] font-semibold !text-white transition hover:bg-[#174426]"
          >
            Xem chi tiết
          </Link>
        )}
      </div>
    </div>
  )
}

export default function ChatMessageList({
  messages = [],
  isTyping = false,
  quickReplies = [],
  onQuickReply,
  onRetry,
  onViewJobDetail,
}) {
  const bottomRef = useRef(null)
  const copyTimerRef = useRef(null)
  const [copiedId, setCopiedId] = useState(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length, isTyping])

  useEffect(() => {
    return () => {
      if (copyTimerRef.current) clearTimeout(copyTimerRef.current)
    }
  }, [])

  const handleCopy = async (id, text) => {
    try {
      await navigator.clipboard?.writeText(text)
      setCopiedId(id)
      if (copyTimerRef.current) clearTimeout(copyTimerRef.current)
      copyTimerRef.current = setTimeout(() => setCopiedId(null), 1500)
    } catch {
      // Bỏ qua nếu trình duyệt chặn quyền clipboard
    }
  }

  return (
    <div
      role="log"
      aria-live="polite"
      aria-label="Nội dung cuộc trò chuyện"
      className="flex-1 space-y-3 overflow-y-auto px-4 py-4"
    >
      {messages.map((msg, index) => {
        const isUser = msg.role === 'user'
        const isWelcomeStep = index === 0 && messages.length === 1 && !isUser

        return (
          <div key={msg.id} className="space-y-2">
            <div
              className={`group flex items-end gap-2 ${
                isUser ? 'justify-end' : 'justify-start'
              }`}
            >
              {!isUser && <BotAvatar />}

              <div
                className={`max-w-[82%] ${
                  isUser ? 'flex flex-col items-end' : 'flex flex-col items-start'
                }`}
              >
                {msg.isError ? (
                  <div className="rounded-2xl rounded-bl-sm border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs leading-relaxed text-red-700">
                    <p>{msg.content}</p>
                    {msg.retryText && (
                      <button
                        type="button"
                        onClick={() => onRetry?.(msg)}
                        className="mt-2 rounded-full border border-red-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-red-600 transition hover:bg-red-100"
                      >
                        Thử lại
                      </button>
                    )}
                  </div>
                ) : (
                  <div
                    className={`whitespace-pre-line break-words px-3.5 py-2.5 text-[13px] leading-relaxed ${
                      isUser
                        ? 'rounded-2xl rounded-br-sm bg-[#1E5631] text-white'
                        : 'rounded-2xl rounded-bl-sm border border-[#1E5631]/15 bg-white text-[#1A241E] shadow-sm'
                    }`}
                  >
                    {isUser ? msg.content : formatChatContent(msg.content)}
                  </div>
                )}

                {Array.isArray(msg.actions) && msg.actions.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {msg.actions.map((action) => (
                      <Link
                        key={`${action.path}-${action.label}`}
                        to={action.path}
                        className="inline-flex items-center rounded-full border border-[#1E5631]/25 bg-[#E6FADD] px-3 py-1 text-[11px] font-semibold text-[#1E5631] transition hover:bg-[#d5f5c6]"
                      >
                        {action.label} →
                      </Link>
                    ))}
                  </div>
                )}

                {Array.isArray(msg.jobs) && msg.jobs.length > 0 && (
                  <div className="mt-2 w-full min-w-[230px] space-y-2">
                    {msg.jobs.map((job) => (
                      <JobSuggestionCard
                        key={job.id}
                        job={job}
                        onViewJobDetail={onViewJobDetail}
                      />
                    ))}
                  </div>
                )}

                <div className="mt-1 flex items-center gap-2 px-1">
                  <span className="text-[10px] text-gray-400">
                    {formatTime(msg.createdAt)}
                  </span>

                  {!isUser && !msg.isError && (
                    <button
                      type="button"
                      onClick={() => handleCopy(msg.id, msg.content)}
                      className="text-[10px] font-medium text-[#1E5631]/70 opacity-0 transition hover:text-[#1E5631] focus:opacity-100 group-hover:opacity-100"
                    >
                      {copiedId === msg.id ? 'Đã sao chép' : 'Sao chép'}
                    </button>
                  )}
                </div>
              </div>
            </div>

            {isWelcomeStep && !isTyping && (
              <ChatQuickReplies
                items={quickReplies}
                onSelect={onQuickReply}
                disabled={isTyping}
              />
            )}
          </div>
        )
      })}

      {isTyping && (
        <div className="flex items-end gap-2">
          <BotAvatar />
          <div
            aria-label="Trợ lý đang trả lời"
            className="flex items-center gap-1 rounded-2xl rounded-bl-sm border border-[#1E5631]/15 bg-white px-4 py-3 shadow-sm"
          >
            <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#4CAF50] [animation-delay:-0.3s]" />
            <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#4CAF50] [animation-delay:-0.15s]" />
            <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#4CAF50]" />
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}