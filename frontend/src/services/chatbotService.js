const CANDIDATE_QUICK_REPLIES = [
  'Cách sửa CV để tăng điểm ATS?',
  'Gợi ý việc làm phù hợp với tôi',
  'Mẫu mô tả kinh nghiệm cho sinh viên mới ra trường',
]

const RECRUITER_QUICK_REPLIES = [
  'Gợi ý viết JD Frontend Developer',
  'Tiêu chí lọc nhanh CV thực tập sinh',
  'Cách đăng tin tuyển dụng hiệu quả?',
]

const MOCK_JOBS = [
  {
    id: 'mock-job-1',
    title: 'Frontend Developer (ReactJS)',
    company: 'CView Partner Tech',
    location: 'Hà Nội · Hybrid',
    salary: '12 – 18 triệu',
    matchScore: 88,
    url: '/jobs',
  },
  {
    id: 'mock-job-2',
    title: 'Thực tập sinh UI/UX & Frontend',
    company: 'GreenLeaf Digital',
    location: 'TP. Hồ Chí Minh · Offline',
    salary: '4 – 6 triệu',
    matchScore: 81,
    url: '/jobs',
  },
]

export function createMessage({
  role,
  content,
  jobs = [],
  isError = false,
  retryText = '',
}) {
  return {
    id: `msg-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    role,
    content,
    jobs,
    isError,
    retryText,
    createdAt: new Date().toISOString(),
  }
}

export function getQuickReplies(role = 'CANDIDATE') {
  return role === 'RECRUITER' ? RECRUITER_QUICK_REPLIES : CANDIDATE_QUICK_REPLIES
}

export function getWelcomeMessage(role = 'CANDIDATE', displayName = '') {
  const greetingName = displayName ? ` ${displayName}` : ''
  const content =
    role === 'RECRUITER'
      ? `Chào${greetingName}! Mình là trợ lý AI của CView.\nMình có thể gợi ý viết JD, tiêu chí lọc CV hoặc tối ưu tin tuyển dụng giúp bạn.`
      : `Chào${greetingName}! Mình là trợ lý AI của CView.\nBạn cần tư vấn sửa CV, luyện phỏng vấn hay gợi ý việc làm phù hợp?`

  return createMessage({ role: 'assistant', content })
}

function buildMockReply(rawText, role) {
  const text = rawText.toLowerCase().trim()

  if (role === 'RECRUITER') {
    if (text.includes('jd') || text.includes('frontend') || text.includes('mô tả')) {
      return {
        content:
          'Khung JD ngắn gọn cho Frontend Developer:\n' +
          '• Mục tiêu vai trò (2–3 câu ngắn)\n' +
          '• Yêu cầu cốt lõi: ReactJS, HTML/CSS/Tailwind, REST API, Git\n' +
          '• Điểm cộng: từng tối ưu hiệu năng, responsive mobile\n' +
          '• Quyền lợi & quy trình phỏng vấn (ghi rõ số vòng)\n\n' +
          'Bạn có thể đưa khung này vào trang Đăng tuyển để xuất bản ngay.',
        jobs: [],
      }
    }

    if (text.includes('lọc') || text.includes('tiêu chí') || text.includes('thực tập')) {
      return {
        content:
          'Gợi ý 3 tiêu chí lọc nhanh CV thực tập sinh:\n' +
          '1. Có ít nhất 1–2 đồ án/dự án thực tế kèm link GitHub hoặc demo\n' +
          '2. Hiểu nền tảng đúng vị trí (không cần quá nhiều công nghệ phụ)\n' +
          '3. Trình bày gọn 1 trang, rõ vai trò cá nhân trong từng dự án.',
        jobs: [],
      }
    }

    if (text.includes('đăng tin') || text.includes('hiệu quả')) {
      return {
        content:
          'Để tin tuyển dụng nhận nhiều CV chất lượng hơn:\n' +
          '• Tiêu đề rõ vị trí + cấp bậc (VD: Junior React Developer)\n' +
          '• Công khai khoảng lương và hình thức làm việc (Online/Offline/Hybrid)\n' +
          '• Tách tối đa 5–6 gạch đầu dòng cho mục yêu cầu bắt buộc.',
        jobs: [],
      }
    }
  }

  if (text.includes('ats') || text.includes('sửa cv') || text.includes('cải thiện')) {
    return {
      content:
        '4 mẹo nhanh giúp tăng điểm ATS cho CV:\n' +
        '1. Giữ bố cục 1 cột rõ ràng, tránh lạm dụng bảng biểu hoặc ảnh thay chữ\n' +
        '2. Dùng đúng từ khóa kỹ năng có trong JD bạn ứng tuyển\n' +
        '3. Viết mô tả kèm con số cụ thể (VD: giảm 30% thời gian tải trang)\n' +
        '4. Xuất file PDF chuẩn văn bản (không phải ảnh scan) rồi tải lên mục Phân tích CV.',
      jobs: [],
    }
  }

  if (
    text.includes('việc làm') ||
    text.includes('gợi ý') ||
    text.includes('tìm việc') ||
    text.includes('job')
  ) {
    return {
      content:
        'Dưới đây là một số vị trí gợi ý mẫu để xem trước giao diện thẻ việc làm:',
      jobs: MOCK_JOBS,
    }
  }

  if (text.includes('sinh viên') || text.includes('mới ra trường') || text.includes('mẫu')) {
    return {
      content:
        'Nếu chưa có kinh nghiệm đi làm, bạn hãy thay bằng mục Dự án nổi bật theo công thức:\n' +
        '• Tên dự án & vai trò của bạn\n' +
        '• Công nghệ đã dùng (VD: React, Tailwind, REST API)\n' +
        '• Kết quả cụ thể + link GitHub/demo\n\n' +
        'Mẫu: "Xây dựng giao diện bộ lọc và phân tích CV cho web CView bằng ReactJS & Tailwind, tối ưu hiển thị trên cả desktop và mobile."',
      jobs: [],
    }
  }

  if (text.includes('phỏng vấn')) {
    return {
      content:
        'Khi trả lời câu hỏi về dự án hoặc tình huống, hãy bám theo cấu trúc STAR:\n' +
        '• Situation: bối cảnh ngắn gọn\n' +
        '• Task: việc bạn phụ trách\n' +
        '• Action: cách bạn xử lý cụ thể\n' +
        '• Result: kết quả đạt được hoặc bài học rút ra.',
      jobs: [],
    }
  }

  return {
    content:
      `Mình đã nhận được câu hỏi: "${rawText}".\n` +
      'Hiện tại đây là phản hồi mẫu (mock) ở phần giao diện. Khi nối API Backend, câu trả lời sẽ được tạo trực tiếp theo dữ liệu thật của hệ thống.',
    jobs: [],
  }
}

export async function sendChatMessage({ message, role = 'CANDIDATE' }) {
  const delay = 750 + Math.floor(Math.random() * 400)

  // TODO: Thay bằng call API thật từ Backend khi sẵn sàng
  // Ví dụ: return apiClient.post('/chatbot/messages', { message, role, history })
  await new Promise((resolve) => setTimeout(resolve, delay))

  return buildMockReply(message, role)
}