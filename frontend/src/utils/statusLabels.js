const ACCOUNT_STATUS_LABELS = {
  ACTIVE: 'Đang hoạt động',
  LOCKED: 'Đã khóa',
  SUSPENDED: 'Đã khóa',
  INACTIVE: 'Ngừng hoạt động',
  PENDING: 'Chờ kích hoạt',
}

const JOB_STATUS_LABELS = {
  PENDING: 'Chờ duyệt',
  APPROVED: 'Đã duyệt',
  PUBLISHED: 'Đã duyệt',
  REJECTED: 'Từ chối',
  CLOSED: 'Đã đóng',
  EXPIRED: 'Đã đóng',
  DRAFT: 'Bản nháp',
}

const RECRUITER_VERIFICATION_STATUS_LABELS = {
  VERIFIED: 'Đã xác thực',
  PENDING: 'Chờ xác thực',
  UNVERIFIED: 'Chưa xác thực',
  REJECTED: 'Từ chối xác thực',
}

const ROLE_LABELS = {
  ADMIN: 'Quản trị viên',
  RECRUITER: 'Nhà tuyển dụng',
  CANDIDATE: 'Ứng viên',
}

const INCIDENT_SEVERITY_LABELS = {
  CRITICAL: 'Nghiêm trọng',
  HIGH: 'Cao',
  MEDIUM: 'Trung bình',
  LOW: 'Thấp',
  ERROR: 'Lỗi',
  WARNING: 'Cảnh báo',
}

const INCIDENT_STATUS_LABELS = {
  OPEN: 'Chưa xử lý',
  UNRESOLVED: 'Chưa xử lý',
  RESOLVED: 'Đã xử lý',
}

const SECURITY_EVENT_LABELS = {
  LOGIN_SUCCESS: 'Đăng nhập thành công',
  LOGIN_FAILED: 'Đăng nhập thất bại',
  ACCOUNT_LOCKED: 'Tài khoản bị khóa',
}

const SERVICE_LABELS = {
  AUTH_SERVICE: 'Dịch vụ xác thực',
  CV_PARSER: 'Bộ phân tích CV',
  MATCHING_ENGINE: 'Bộ máy ghép cặp',
  JOB_MODERATION: 'Kiểm duyệt tin tuyển dụng',
}

function getLabel(value, labels, fallback) {
  if (typeof value !== 'string' || !value.trim()) return fallback
  return labels[value.trim().toUpperCase()] || fallback
}

export function getAccountStatusLabel(status) {
  return getLabel(status, ACCOUNT_STATUS_LABELS, 'Trạng thái tài khoản khác')
}

export function getJobStatusLabel(status) {
  return getLabel(status, JOB_STATUS_LABELS, 'Trạng thái tin khác')
}

export function getRecruiterVerificationStatusLabel(status) {
  return getLabel(status, RECRUITER_VERIFICATION_STATUS_LABELS, 'Trạng thái xác thực khác')
}

export function getRoleLabel(role) {
  return getLabel(role, ROLE_LABELS, 'Vai trò khác')
}

export function getIncidentSeverityLabel(severity) {
  return getLabel(severity, INCIDENT_SEVERITY_LABELS, 'Mức độ khác')
}

export function getIncidentStatusLabel(status) {
  return getLabel(status, INCIDENT_STATUS_LABELS, 'Trạng thái xử lý khác')
}

export function getSecurityEventLabel(eventType) {
  return getLabel(eventType, SECURITY_EVENT_LABELS, 'Sự kiện khác')
}

export function getServiceLabel(service) {
  return getLabel(service, SERVICE_LABELS, 'Phân hệ khác')
}
