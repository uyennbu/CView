import { useEffect, useState } from 'react'

export default function SuccessAlert({ message, onClose }) {
  const [visible, setVisible] = useState(Boolean(message))

  useEffect(() => {
    if (!message) return undefined
    const timer = setTimeout(() => {
      setVisible(false)
      onClose?.()
    }, 4500)
    return () => clearTimeout(timer)
  }, [message, onClose])

  if (!message || !visible) return null

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed left-1/2 top-5 z-50 flex w-[calc(100%-2rem)] max-w-md -translate-x-1/2 items-center justify-between gap-3 rounded-2xl border border-[#4CAF50] bg-[#E6FADD] px-4 py-3 text-sm font-semibold text-[#1E5631] shadow-lg"
    >
      <div className="flex items-center gap-2.5">
        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#43A948] text-xs font-bold text-white">
          ✓
        </span>
        <span>{message}</span>
      </div>

      <button
        type="button"
        onClick={() => {
          setVisible(false)
          onClose?.()
        }}
        aria-label="Đóng thông báo"
        className="shrink-0 rounded-lg px-1.5 py-0.5 text-xs font-bold text-[#1E5631]/70 transition hover:bg-[#1E5631]/10 hover:text-[#1E5631]"
      >
        ✕
      </button>
    </div>
  )
}
