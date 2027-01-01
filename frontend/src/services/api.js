// frontend/src/services/api.js
export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

let refreshPromise = null;

async function refreshAccessToken() {
  if (refreshPromise) return refreshPromise;
  const refreshToken = localStorage.getItem('refresh_token');
  if (!refreshToken) return null;

  refreshPromise = (async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!res.ok) return null;
      const data = await res.json();
      if (data?.access_token) {
        localStorage.setItem('access_token', data.access_token);
        if (data.refresh_token) {
          localStorage.setItem('refresh_token', data.refresh_token);
        }
        return data.access_token;
      }
      return null;
    } catch {
      return null;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

const TECHNICAL_ERROR_PATTERNS = [
  /traceback/i,
  /sqlalchemy/i,
  /psycopg2/i,
  /pydantic/i,
  /syntaxerror/i,
  /typeerror/i,
  /referenceerror/i,
  /failed to fetch/i,
  /networkerror/i,
  /load failed/i,
  /unexpected token/i,
  /^\s*[[{]/,
]

function sanitizeErrorMessage(rawMessage, statusCode = 0) {
  if (statusCode >= 500) {
    return 'Hệ thống đang gặp sự cố tạm thời. Vui lòng thử lại sau.'
  }

  if (typeof rawMessage !== 'string') {
    return 'Đã xảy ra lỗi khi xử lý yêu cầu. Vui lòng thử lại.'
  }

  const trimmed = rawMessage.trim()
  if (!trimmed) {
    return 'Đã xảy ra lỗi khi xử lý yêu cầu. Vui lòng thử lại.'
  }

  if (TECHNICAL_ERROR_PATTERNS.some((pattern) => pattern.test(trimmed))) {
    if (statusCode === 422) {
      return 'Dữ liệu nhập vào chưa hợp lệ. Vui lòng kiểm tra lại.'
    }
    return 'Đã xảy ra lỗi trong quá trình xử lý. Vui lòng thử lại.'
  }

  return trimmed
}

function extractErrorMessage(data, statusCode) {
  if (statusCode >= 500) {
    return 'Hệ thống đang gặp sự cố tạm thời. Vui lòng thử lại sau.'
  }

  const errorDetail = data?.detail ?? data?.message
  if (typeof errorDetail === 'string') {
    return sanitizeErrorMessage(errorDetail, statusCode)
  }

  if (Array.isArray(errorDetail) && errorDetail.length > 0) {
    const firstMsg = errorDetail[0]?.msg
    if (typeof firstMsg === 'string') {
      return sanitizeErrorMessage(firstMsg, statusCode)
    }
    return 'Dữ liệu nhập vào chưa hợp lệ. Vui lòng kiểm tra lại.'
  }

  if (statusCode === 404) {
    return 'Không tìm thấy dữ liệu yêu cầu.'
  }
  if (statusCode === 403) {
    return 'Bạn không có quyền thực hiện thao tác này.'
  }
  if (statusCode === 422) {
    return 'Dữ liệu nhập vào chưa hợp lệ. Vui lòng kiểm tra lại.'
  }
  return 'Thao tác không thành công. Vui lòng thử lại.'
}

export async function apiRequest(endpoint, options = {}) {
  const token = localStorage.getItem('access_token');
  const { _retried, silentOnAuthError, ...fetchOptions } = options;

  const isFormData = fetchOptions.body instanceof FormData;
  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...fetchOptions.headers,
  };

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...fetchOptions,
      headers,
    });
  } catch {
    throw new Error('Không thể kết nối tới máy chủ. Vui lòng kiểm tra mạng và thử lại.');
  }

  let data = null;
  const contentType = response.headers.get('content-type');
  if (contentType && contentType.includes('application/json')) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    if (
      response.status === 401 &&
      token &&
      !_retried &&
      !endpoint.includes('/login') &&
      !endpoint.includes('/auth/refresh')
    ) {
      const newToken = await refreshAccessToken();
      if (newToken) {
        return apiRequest(endpoint, { ...fetchOptions, silentOnAuthError, _retried: true });
      }
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      if (!silentOnAuthError) {
        window.dispatchEvent(new CustomEvent('cview:session-expired'));
      }
      const sessionErr = new Error('Đã hết phiên đăng nhập, yêu cầu đăng nhập lại.');
      sessionErr.isSessionExpired = true;
      throw sessionErr;
    }

    throw new Error(extractErrorMessage(data, response.status));
  }

  return data;
}
