import { apiRequest } from './api'

const DEFAULT_QUICK_REPLIES = [
  'Hướng dẫn cách sử dụng phân tích CV trên CView',
  'Tìm hiểu về chuẩn ATS',
  'Gợi ý top việc làm phổ biến hiện nay',
]

const WORKPLACE_LABELS = {
  ONSITE: 'Tại văn phòng',
  OFFLINE: 'Offline',
  HYBRID: 'Hybrid',
  REMOTE: 'Remote',
}

export function createMessage({
  id,
  role,
  content,
  jobs = [],
  actions = [],
  isError = false,
  retryText = '',
  createdAt,
}) {
  return {
    id: id || `msg-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    role,
    content,
    jobs,
    actions,
    isError,
    retryText,
    createdAt: createdAt || new Date().toISOString(),
  }
}

export function getQuickReplies() {
  return DEFAULT_QUICK_REPLIES
}

export function getWelcomeMessage(role = 'CANDIDATE', displayName = '') {
  const greetingName = displayName ? ` ${displayName}` : ''
  const content =
    role === 'RECRUITER'
      ? `Chào${greetingName}! Mình là trợ lý AI của CView.\nMình có thể gợi ý viết JD, tiêu chí lọc CV hoặc tối ưu tin tuyển dụng giúp bạn.`
      : `Chào${greetingName}! Mình là trợ lý AI của CView.\nBạn cần tư vấn sửa CV, luyện phỏng vấn hay gợi ý việc làm phù hợp?`

  return createMessage({ role: 'assistant', content, id: 'welcome-msg' })
}

function mapSuggestedJob(job) {
  const workplace = WORKPLACE_LABELS[job.workplace_type] || job.workplace_type || ''
  const location = [job.city, workplace].filter(Boolean).join(' · ') || 'Toàn quốc'

  return {
    id: job.job_post_id,
    title: job.title,
    company: job.company_name,
    location,
    salary: job.salary_text || '',
    matchScore: null,
    url: job.job_post_id
      ? `/jobs?jobId=${encodeURIComponent(job.job_post_id)}`
      : '/jobs',
  }
}

function mapSuggestedAction(action) {
  return {
    label: action.label,
    path: action.path || '/',
  }
}

function buildGuestHistory(messages = []) {
  return messages
    .filter((msg) => !msg.isError && msg.id !== 'welcome-msg' && msg.content?.trim())
    .slice(-20)
    .map((msg) => ({
      role: msg.role === 'user' ? 'USER' : 'ASSISTANT',
      content: msg.content.trim().slice(0, 4000),
    }))
}

export async function sendChatMessage({
  message,
  conversationId = null,
  history = [],
  isAuthenticated = false,
}) {
  const payload = {
    message: message.trim().slice(0, 2000),
    ...(isAuthenticated && conversationId ? { conversation_id: conversationId } : {}),
    history: isAuthenticated ? [] : buildGuestHistory(history),
  }

  const data = await apiRequest('/chatbot/ask', {
    method: 'POST',
    body: JSON.stringify(payload),
  })

  return {
    conversationId: data?.conversation_id || null,
    isAuthenticated: Boolean(data?.is_authenticated),
    personalized: Boolean(data?.personalized),
    intent: data?.intent || '',
    content: data?.reply || '',
    actions: Array.isArray(data?.suggested_actions)
      ? data.suggested_actions.map(mapSuggestedAction)
      : [],
    jobs: Array.isArray(data?.suggested_jobs)
      ? data.suggested_jobs.map(mapSuggestedJob)
      : [],
    createdAt: data?.created_at || new Date().toISOString(),
  }
}

export async function listChatbotConversations({ page = 1, limit = 10 } = {}) {
  return apiRequest(`/chatbot/conversations?page=${page}&limit=${limit}`)
}

export async function getChatbotConversationDetail(conversationId) {
  const data = await apiRequest(`/chatbot/conversations/${conversationId}`)
  const messages = Array.isArray(data?.messages)
    ? data.messages.map((msg) =>
        createMessage({
          id: `db-${msg.message_id}`,
          role: msg.sender === 'USER' ? 'user' : 'assistant',
          content: msg.content,
          actions: Array.isArray(msg.suggested_actions)
            ? msg.suggested_actions.map(mapSuggestedAction)
            : [],
          jobs: Array.isArray(msg.suggested_jobs)
            ? msg.suggested_jobs.map(mapSuggestedJob)
            : [],
          createdAt: msg.created_at,
        })
      )
    : []

  return {
    conversationId: data?.conversation_id || conversationId,
    title: data?.title || '',
    messages,
  }
}

export async function deleteChatbotConversation(conversationId) {
  return apiRequest(`/chatbot/conversations/${conversationId}`, {
    method: 'DELETE',
  })
}