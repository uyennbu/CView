// frontend/src/services/api.js
export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

let refreshPromise = null;

async function refreshAccessToken() {
  if (refreshPromise) return refreshPromise;

  refreshPromise = (async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
      });
      return res.ok;
    } catch {
      return false;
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

export function isGlobalAlertError(err) {
  return Boolean(err?.isSessionExpired || err?.isServerError);
}

export async function apiRequest(endpoint, options = {}) {
  const { _retried, silentOnAuthError, ...fetchOptions } = options;

  const isFormData = fetchOptions.body instanceof FormData;
  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...fetchOptions.headers,
  };

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...fetchOptions,
      credentials: 'include',
      headers,
    });
  } catch {
    const netMsg = 'Không thể kết nối tới máy chủ. Vui lòng kiểm tra mạng và thử lại.';
    if (!silentOnAuthError) {
      window.dispatchEvent(new CustomEvent('cview:server-error', { detail: { message: netMsg } }));
    }
    const netErr = new Error(netMsg);
    netErr.isServerError = true;
    throw netErr;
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
      !_retried &&
      !endpoint.includes('/login') &&
      !endpoint.includes('/auth/refresh') &&
      !endpoint.includes('/auth/logout')
    ) {
      const refreshed = await refreshAccessToken();
      if (refreshed) {
        return apiRequest(endpoint, { ...fetchOptions, silentOnAuthError, _retried: true });
      }
      if (!silentOnAuthError) {
        window.dispatchEvent(new CustomEvent('cview:session-expired'));
      }
      const sessionErr = new Error('Đã hết phiên đăng nhập, yêu cầu đăng nhập lại.');
      sessionErr.isSessionExpired = true;
      throw sessionErr;
    }

    if (response.status >= 500) {
      const serverMsg = extractErrorMessage(data, response.status);
      if (!silentOnAuthError) {
        window.dispatchEvent(new CustomEvent('cview:server-error', { detail: { message: serverMsg } }));
      }
      const serverErr = new Error(serverMsg);
      serverErr.isServerError = true;
      throw serverErr;
    }

    throw new Error(extractErrorMessage(data, response.status));
  }

  return data;
}
