// frontend/src/services/api.js
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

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

export async function apiRequest(endpoint, options = {}) {
  const token = localStorage.getItem('access_token');
  const { _retried, silentOnAuthError, ...fetchOptions } = options;

  const isFormData = fetchOptions.body instanceof FormData;
  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...fetchOptions.headers,
  };

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...fetchOptions,
    headers,
  });

  let data = null;
  const contentType = response.headers.get('content-type');
  if (contentType && contentType.includes('application/json')) {
    data = await response.json();
  }

  if (!response.ok) {
    const errorDetail = (data && data.detail) || (data && data.message) || `Lỗi ${response.status}: Thao tác thất bại`;
    const message = typeof errorDetail === 'string' ? errorDetail : JSON.stringify(errorDetail);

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

    throw new Error(message);
  }

  return data;
}
