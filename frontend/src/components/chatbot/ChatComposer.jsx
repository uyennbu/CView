import { useEffect, useRef } from 'react'

export default function ChatComposer({
  value,
  onChange,
  onSend,
  disabled = false,
  placeholder = 'Nhập câu hỏi của bạn...',
}) {
  const textareaRef = useRef(null)

  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 112)}px`
  }, [value])

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      if (!disabled && value.trim()) {
        onSend?.()
      }
    }
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!disabled && value.trim()) {
      onSend?.()
    }
  }

  const canSend = !disabled && Boolean(value.trim())

  return (
    <form
      onSubmit={handleSubmit}
      className="border-t border-[#1E5631]/10 bg-white px-3 pb-3 pt-2.5"
    >
      <div className="flex items-end gap-2 overflow-hidden rounded-2xl border border-[#1E5631]/20 bg-[#FFFFF8] p-1.5 transition focus-within:border-[#1E5631] focus-within:ring-2 focus-within:ring-[#1E5631]/15">
        <textarea
          ref={textareaRef}
          rows={1}
          value={value}
          disabled={disabled}
          onChange={(e) => onChange?.(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          aria-label="Nhập tin nhắn"
          style={{
            outline: 'none',
            outlineOffset: 0,
            border: 'none',
            boxShadow: 'none',
            backgroundColor: 'transparent',
            padding: '8px 10px',
            lineHeight: '20px',
          }}
          className="max-h-28 min-h-[36px] min-w-0 flex-1 resize-none rounded-xl border-0 bg-transparent px-2.5 py-2 text-[13px] text-[#1A241E] placeholder-gray-400 shadow-none outline-none ring-0 focus:border-0 focus:outline-none focus:ring-0 focus-visible:outline-none disabled:opacity-60"
        />

        <button
          type="submit"
          disabled={!canSend}
          aria-label="Gửi tin nhắn"
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#1E5631] text-white transition hover:bg-[#174426] disabled:cursor-not-allowed disabled:bg-gray-200 disabled:text-gray-400"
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
            <path d="m22 2-7 20-4-9-9-4Z" />
            <path d="M22 2 11 13" />
          </svg>
        </button>
      </div>

      <p className="mt-1.5 text-center text-[10px] text-gray-400">
        Enter để gửi · Shift + Enter để xuống dòng
      </p>
    </form>
  )
}