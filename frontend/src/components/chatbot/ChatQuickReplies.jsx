export default function ChatQuickReplies({
  items = [],
  onSelect,
  disabled = false,
}) {
  if (!items.length) return null

  return (
    <div className="flex flex-wrap gap-2 pl-9 pt-1">
      {items.map((item) => (
        <button
          key={item}
          type="button"
          disabled={disabled}
          onClick={() => onSelect?.(item)}
          className="rounded-2xl border border-[#1E5631]/20 bg-[#E6FADD]/70 px-3 py-1.5 text-left text-xs font-medium leading-snug text-[#1E5631] transition hover:border-[#1E5631]/40 hover:bg-[#E6FADD] disabled:cursor-not-allowed disabled:opacity-50"
        >
          {item}
        </button>
      ))}
    </div>
  )
}