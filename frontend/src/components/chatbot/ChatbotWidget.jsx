import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import {
  createMessage,
  getChatbotConversationDetail,
  getQuickReplies,
  getWelcomeMessage,
  listChatbotConversations,
  sendChatMessage,
} from '../../services/chatbotService'
import ChatComposer from './ChatComposer'
import ChatMessageList from './ChatMessageList'
import JobDetailModal from '../jobs/JobDetailModal'

const HIDDEN_PATHS = ['/login', '/register', '/recruiter/login', '/admin']
const STORAGE_PREFIX = 'cview_chatbot_history_'

function loadStoredMessages(storageKey, roleKey, displayName) {
  try {
    const raw = sessionStorage.getItem(storageKey)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed) && parsed.length > 0) {
        return parsed
      }
    }
  } catch {
    // Bỏ qua nếu trình duyệt chặn sessionStorage
  }
  return [getWelcomeMessage(roleKey, displayName)]
}

function ChatbotPanel({
  storageKey,
  roleKey,
  displayName,
  isAuthenticated,
  onClose,
}) {
  const convStorageKey = `${storageKey}_conv`
  const [messages, setMessages] = useState(() =>
    loadStoredMessages(storageKey, roleKey, displayName)
  )
  const [conversationId, setConversationId] = useState(() => {
    if (!isAuthenticated) return null
    try {
      return sessionStorage.getItem(convStorageKey) || null
    } catch {
      return null
    }
  })
  const [inputValue, setInputValue] = useState('')
  const [detailJobId, setDetailJobId] = useState(null)
  const [isSending, setIsSending] = useState(false)
  const isMountedRef = useRef(true)

  useEffect(() => {
    isMountedRef.current = true
    return () => {
      isMountedRef.current = false
    }
  }, [])

  useEffect(() => {
    if (!isAuthenticated) return undefined
    let cancelled = false

    const hydrateConversation = async () => {
      try {
        let targetConvId = null
        try {
          targetConvId = sessionStorage.getItem(convStorageKey)
        } catch {
          targetConvId = null
        }

        if (!targetConvId) {
          const listRes = await listChatbotConversations({ page: 1, limit: 1 })
          targetConvId = listRes?.items?.[0]?.conversation_id || null
        }

        if (!targetConvId || cancelled) return

        const detail = await getChatbotConversationDetail(targetConvId)
        if (cancelled || !isMountedRef.current) return

        setConversationId(detail.conversationId)
        try {
          sessionStorage.setItem(convStorageKey, detail.conversationId)
        } catch {
          // Bỏ qua
        }

        if (detail.messages.length > 0) {
          setMessages(detail.messages)
        }
      } catch {
        try {
          sessionStorage.removeItem(convStorageKey)
        } catch {
          // Bỏ qua
        }
      }
    }

    hydrateConversation()
    return () => {
      cancelled = true
    }
  }, [isAuthenticated, convStorageKey])

  useEffect(() => {
    try {
      const persistable = messages.filter((msg) => !msg.isError)
      sessionStorage.setItem(storageKey, JSON.stringify(persistable))
    } catch {
      // Bỏ qua lỗi lưu trữ cục bộ
    }
  }, [messages, storageKey])

  const sendText = async (rawText) => {
    const text = rawText.trim()
    if (!text || isSending) return

    const historySnapshot = messages
    const userMsg = createMessage({ role: 'user', content: text })
    setMessages((prev) => [...prev, userMsg])
    setInputValue('')
    setIsSending(true)

    try {
      const reply = await sendChatMessage({
        message: text,
        conversationId,
        history: historySnapshot,
        isAuthenticated,
      })
      if (!isMountedRef.current) return

      if (reply.conversationId) {
        setConversationId(reply.conversationId)
        try {
          sessionStorage.setItem(convStorageKey, reply.conversationId)
        } catch {
          // Bỏ qua
        }
      }

      setMessages((prev) => [
        ...prev,
        createMessage({
          role: 'assistant',
          content: reply.content,
          jobs: reply.jobs || [],
          actions: reply.actions || [],
          createdAt: reply.createdAt,
        }),
      ])
    } catch (err) {
      if (!isMountedRef.current) return
      setMessages((prev) => [
        ...prev,
        createMessage({
          role: 'assistant',
          content:
            err?.message || 'Không thể kết nối tới trợ lý lúc này. Bạn thử lại nhé.',
          isError: true,
          retryText: text,
        }),
      ])
    } finally {
      if (isMountedRef.current) {
        setIsSending(false)
      }
    }
  }

  const handleRetry = (errorMsg) => {
    if (!errorMsg?.retryText || isSending) return
    setMessages((prev) => prev.filter((msg) => msg.id !== errorMsg.id))
    sendText(errorMsg.retryText)
  }

  const handleReset = () => {
    try {
      sessionStorage.removeItem(storageKey)
      sessionStorage.removeItem(convStorageKey)
    } catch {
      // Bỏ qua
    }
    setConversationId(null)
    setInputValue('')
    setMessages([getWelcomeMessage(roleKey, displayName)])
  }

  const subtitle =
    roleKey === 'RECRUITER'
      ? 'Sẵn sàng · Hỗ trợ tuyển dụng'
      : 'Sẵn sàng · Tư vấn CV & việc làm'

  return (
    <section
      aria-label="Trợ lý AI CView"
      className="fixed inset-x-3 bottom-3 top-20 z-40 flex flex-col overflow-hidden rounded-3xl border border-[#1E5631]/15 bg-[#FFFFF8] shadow-2xl sm:inset-auto sm:bottom-5 sm:right-5 sm:h-[540px] sm:max-h-[calc(100vh-2.5rem)] sm:w-[380px]"
    >
      {/* Header */}
      <header className="flex items-center justify-between gap-2 bg-[#1E5631] px-4 py-3 text-white">
        <div className="flex min-w-0 items-center gap-2.5">
          {/* Có thể thay SVG bên dưới bằng thẻ <img> mascot của CView */}
          <div className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#E6FADD] text-[#1E5631]">
            <svg
              className="h-5 w-5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M12 8V4H8" />
              <rect width="16" height="12" x="4" y="8" rx="2" />
              <path d="M15 13v2" />
              <path d="M9 13v2" />
            </svg>
            <span className="absolute bottom-0 right-0 h-2.5 w-2.5 rounded-full border-2 border-[#1E5631] bg-[#4CAF50]" />
          </div>

          <div className="min-w-0">
            <h2 className="truncate text-sm font-bold leading-tight">
              Trợ lý CView AI
            </h2>
            <p className="truncate text-[11px] text-[#E6FADD]/90">{subtitle}</p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-1">
          <button
            type="button"
            onClick={handleReset}
            disabled={isSending}
            title="Cuộc trò chuyện mới"
            aria-label="Cuộc trò chuyện mới"
            className="flex h-8 w-8 items-center justify-center rounded-xl text-[#E6FADD] transition hover:bg-white/15 hover:text-white disabled:opacity-40"
          >
            <svg
              className="h-4 w-4"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
              <path d="M3 3v5h5" />
            </svg>
          </button>

          <button
            type="button"
            onClick={onClose}
            title="Thu nhỏ"
            aria-label="Đóng khung chat"
            className="flex h-8 w-8 items-center justify-center rounded-xl text-[#E6FADD] transition hover:bg-white/15 hover:text-white"
          >
            <svg
              className="h-4 w-4"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M18 6 6 18" />
              <path d="m6 6 12 12" />
            </svg>
          </button>
        </div>
      </header>

      {/* Danh sách tin nhắn */}
      <ChatMessageList
        messages={messages}
        isTyping={isSending}
        quickReplies={getQuickReplies(roleKey)}
        onQuickReply={sendText}
        onRetry={handleRetry}
        onViewJobDetail={(id) => setDetailJobId(id)}
      />

      {/* Thanh nhập liệu */}
      <ChatComposer
        value={inputValue}
        onChange={setInputValue}
        onSend={() => sendText(inputValue)}
        disabled={isSending}
      />

      <JobDetailModal
        jobId={detailJobId}
        onClose={() => setDetailJobId(null)}
      />
    </section>
  )
}

export default function ChatbotWidget() {
  const { user, isAuthenticated } = useAuth()
  const location = useLocation()
  const [isOpen, setIsOpen] = useState(false)

  const isAdmin = Boolean(isAuthenticated && user?.roles?.includes('ADMIN'))
  const isRecruiter = Boolean(isAuthenticated && user?.roles?.includes('RECRUITER'))
  const isHiddenPath = HIDDEN_PATHS.some(
    (path) => location.pathname === path || location.pathname.startsWith(`${path}/`)
  )
  const shouldHide = isHiddenPath || isAdmin

  // Tự đóng khung chat khi chuyển sang trang bị ẩn (như /login, /admin...)
  const [prevShouldHide, setPrevShouldHide] = useState(shouldHide)
  if (shouldHide !== prevShouldHide) {
    setPrevShouldHide(shouldHide)
    if (shouldHide && isOpen) {
      setIsOpen(false)
    }
  }

  // Chỉ gắn event listener phím Escape khi widget đang hiển thị và đang mở
  useEffect(() => {
    if (shouldHide || !isOpen) return undefined
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') setIsOpen(false)
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [shouldHide, isOpen])

  if (shouldHide) return null

  const roleKey = isRecruiter ? 'RECRUITER' : 'CANDIDATE'
  const userScope = isAuthenticated
    ? user?.id ?? user?.user_id ?? user?.username ?? user?.email ?? 'auth'
    : 'guest'
  const storageKey = `${STORAGE_PREFIX}${roleKey}_${userScope}`
  const displayName = isAuthenticated ? user?.full_name || user?.username || '' : ''

  if (isOpen) {
    return (
      <ChatbotPanel
        key={storageKey}
        storageKey={storageKey}
        roleKey={roleKey}
        displayName={displayName}
        isAuthenticated={isAuthenticated}
        onClose={() => setIsOpen(false)}
      />
    )
  }

  return (
    <div className="fixed bottom-5 right-5 z-40 flex items-center gap-2.5">
      <span className="pointer-events-none hidden select-none rounded-full border border-[#1E5631]/15 bg-white px-3 py-1.5 text-xs font-semibold text-[#1E5631] shadow-md sm:block">
        Hỏi AI CView
      </span>

      <button
        type="button"
        onClick={() => setIsOpen(true)}
        aria-label="Mở trợ lý AI CView"
        className="relative flex h-14 w-14 items-center justify-center rounded-full bg-[#1E5631] text-white shadow-lg transition hover:scale-105 hover:bg-[#174426] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4CAF50] focus-visible:ring-offset-2"
      >
        <svg
          className="h-6 w-6"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        </svg>

        <span
          aria-hidden="true"
          className="absolute right-1 top-1 h-3 w-3 rounded-full border-2 border-white bg-[#4CAF50]"
        />
      </button>
    </div>
  )
}