import { useMemo, useState } from 'react'

const SAMPLE_NOTIFICATIONS = [
  {
    id: 'notice-1',
    title: 'Tin tuyển dụng đã được duyệt',
    message:
      'Tin tuyển dụng “Frontend Developer (ReactJS)” đã được duyệt và hiện đã hiển thị trên CView.',
    time: '10 phút trước',
    read: false,
    type: 'success',
  },
  {
    id: 'notice-2',
    title: 'Có ứng viên mới phù hợp',
    message:
      'Một hồ sơ ứng viên mới có kỹ năng phù hợp với vị trí bạn đang tuyển. Hãy truy cập trang quản lý tuyển dụng để xem thêm.',
    time: '2 giờ trước',
    read: false,
    type: 'candidate',
  },
  {
    id: 'notice-3',
    title: 'Nhắc nhở cập nhật tin tuyển dụng',
    message:
      'Bạn nên kiểm tra lại mô tả và thông tin các tin tuyển dụng đang hoạt động để tăng khả năng tiếp cận ứng viên.',
    time: 'Hôm qua',
    read: true,
    type: 'reminder',
  },
]

const typeStyles = {
  success: 'bg-[#E6FADD] text-[#1E5631]',
  candidate: 'bg-[#EEF2FF] text-[#5865A8]',
  reminder: 'bg-[#FFF3D9] text-[#9A7024]',
}

export default function NotificationBell() {
  const [open, setOpen] = useState(false)
  const [selected, setSelected] = useState(null)
  const [notifications, setNotifications] = useState(SAMPLE_NOTIFICATIONS)

  const unreadCount = useMemo(
    () => notifications.filter((item) => !item.read).length,
    [notifications],
  )

  const markRead = (id) => {
    setNotifications((items) =>
      items.map((item) =>
        item.id === id ? { ...item, read: true } : item,
      ),
    )
  }

  const openDetail = (item) => {
    markRead(item.id)
    setSelected({ ...item, read: true })
    setOpen(false)
  }

  const removeNotification = (id) => {
    setNotifications((items) =>
      items.filter((item) => item.id !== id),
    )

    if (selected?.id === id) {
      setSelected(null)
    }
  }

  return (
    <div className="relative">
      {/* Nút chuông */}
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-label={`Thông báo${unreadCount ? `, ${unreadCount} chưa đọc` : ''}`}
        aria-expanded={open}
        className="relative flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-[#1E5631]/15 bg-white text-[#1E5631] shadow-sm transition hover:bg-[#E6FADD] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4CAF50]"
      >
        <svg
          viewBox="0 0 24 24"
          className="h-5 w-5"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
          <path d="M10 21h4" />
        </svg>

        {unreadCount > 0 && (
          <span className="absolute -right-0.5 -top-0.5 flex h-[18px] min-w-[18px] items-center justify-center rounded-full border-2 border-white bg-[#FF4B6E] px-1 text-[9px] font-extrabold text-white">
            {unreadCount}
          </span>
        )}
      </button>

      {/* Dropdown thông báo */}
      {open && (
        <>
          <button
            type="button"
            aria-label="Đóng danh sách thông báo"
            className="fixed inset-0 z-40 cursor-default"
            onClick={() => setOpen(false)}
          />

          <section
            aria-label="Danh sách thông báo"
            className="absolute right-0 top-12 z-50 w-[min(370px,calc(100vw-28px))] overflow-hidden rounded-2xl border border-[#1E5631]/10 bg-white shadow-[0_18px_55px_rgba(26,36,30,0.16)]"
          >
            <div className="flex items-center justify-between border-b border-gray-100 px-4 py-3.5">
              <div>
                <h2 className="text-sm font-extrabold text-[#1A241E]">
                  Thông báo
                </h2>
                <p className="mt-0.5 text-[11px] text-gray-400">
                  {unreadCount} thông báo chưa đọc
                </p>
              </div>

              <button
                type="button"
                disabled={!unreadCount}
                onClick={() =>
                  setNotifications((items) =>
                    items.map((item) => ({ ...item, read: true })),
                  )
                }
                className="text-[11px] font-bold text-[#1E5631] hover:underline disabled:cursor-default disabled:text-gray-300"
              >
                Đánh dấu đã đọc
              </button>
            </div>

            <div className="max-h-[410px] overflow-y-auto">
              {notifications.length === 0 ? (
                <div className="px-5 py-12 text-center">
                  <span className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#F4F8F1] text-[#1E5631]">
                    <svg
                      viewBox="0 0 24 24"
                      className="h-5 w-5"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.7"
                    >
                      <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
                      <path d="M10 21h4" />
                    </svg>
                  </span>

                  <p className="mt-3 text-sm font-bold text-[#1A241E]">
                    Bạn chưa có thông báo
                  </p>

                  <p className="mt-1 text-xs text-gray-400">
                    Các cập nhật mới sẽ xuất hiện tại đây.
                  </p>
                </div>
              ) : (
                notifications.map((item) => (
                  <div
                    key={item.id}
                    className={`group flex gap-3 border-b border-gray-50 px-4 py-3.5 transition hover:bg-[#FAFCF8] ${
                      !item.read ? 'bg-[#F5FBF1]' : 'bg-white'
                    }`}
                  >
                    <span
                      className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
                        typeStyles[item.type] || typeStyles.reminder
                      }`}
                    >
                      <svg
                        viewBox="0 0 24 24"
                        className="h-4 w-4"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.8"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        {item.type === 'success' ? (
                          <path d="m5 12 4 4L19 6" />
                        ) : item.type === 'candidate' ? (
                          <>
                            <circle cx="9" cy="8" r="3" />
                            <path d="M3 20c0-3.3 2.7-6 6-6 1.2 0 2.3.3 3.2.9M16 11v6m-3-3h6" />
                          </>
                        ) : (
                          <>
                            <circle cx="12" cy="12" r="9" />
                            <path d="M12 7v5l3 2" />
                          </>
                        )}
                      </svg>
                    </span>

                    <button
                      type="button"
                      onClick={() => openDetail(item)}
                      className="min-w-0 flex-1 text-left"
                    >
                      <span className="flex items-center gap-2">
                        <span className="block truncate text-xs font-extrabold text-[#1A241E]">
                          {item.title}
                        </span>

                        {!item.read && (
                          <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-[#4CAF50]" />
                        )}
                      </span>

                      <span className="mt-1 block line-clamp-2 text-[11px] leading-relaxed text-gray-500">
                        {item.message}
                      </span>

                      <span className="mt-1.5 block text-[10px] text-gray-400">
                        {item.time} · {item.read ? 'Đã đọc' : 'Chưa đọc'}
                      </span>
                    </button>

                    <button
                      type="button"
                      onClick={() => removeNotification(item.id)}
                      aria-label={`Xóa thông báo: ${item.title}`}
                      title="Xóa thông báo"
                      className="self-start rounded-lg p-1 text-gray-300 transition hover:bg-red-50 hover:text-red-500 sm:opacity-0 sm:group-hover:opacity-100"
                    >
                      <svg
                        viewBox="0 0 24 24"
                        className="h-4 w-4"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.8"
                        strokeLinecap="round"
                      >
                        <path d="M4 7h16M10 11v6m4-6v6M5 7l1 14h12l1-14M9 7V4h6v3" />
                      </svg>
                    </button>
                  </div>
                ))
              )}
            </div>

            <div className="border-t border-gray-100 bg-[#FEFFFA] px-4 py-2.5 text-center text-[10px] text-gray-400">
              Bản xem trước giao diện · Dữ liệu mẫu
            </div>
          </section>
        </>
      )}

      {/* Modal chi tiết */}
      {selected && (
        <div
          className="fixed inset-0 z-[70] flex items-center justify-center bg-[#1A241E]/40 p-4"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              setSelected(null)
            }
          }}
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="notification-detail-title"
            className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-[10px] font-extrabold uppercase tracking-[0.14em] text-[#4CAF50]">
                  Chi tiết thông báo
                </p>

                <h2
                  id="notification-detail-title"
                  className="mt-2 text-lg font-extrabold text-[#1A241E]"
                >
                  {selected.title}
                </h2>
              </div>

              <button
                type="button"
                onClick={() => setSelected(null)}
                aria-label="Đóng"
                className="rounded-lg p-1 text-gray-400 hover:bg-gray-100"
              >
                ✕
              </button>
            </div>

            <p className="mt-4 text-sm leading-7 text-gray-600">
              {selected.message}
            </p>

            <p className="mt-4 text-xs text-gray-400">
              {selected.time} · Đã đọc
            </p>

            <div className="mt-6 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => removeNotification(selected.id)}
                className="rounded-xl border border-red-100 px-4 py-2.5 text-xs font-bold text-red-500 hover:bg-red-50"
              >
                Xóa thông báo
              </button>

              <button
                type="button"
                onClick={() => setSelected(null)}
                className="rounded-xl bg-[#1E5631] px-4 py-2.5 text-xs font-bold text-white hover:bg-[#174426]"
              >
                Đóng
              </button>
            </div>
          </section>
        </div>
      )}
    </div>
  )
}