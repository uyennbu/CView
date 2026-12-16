// frontend/src/context/AuthContext.jsx
import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiRequest } from '../services/api';

const AuthContext = createContext();

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => Boolean(localStorage.getItem('access_token')));

  const logout = useCallback(() => {
    const refreshToken = localStorage.getItem('refresh_token');
    if (refreshToken) {
      apiRequest('/auth/logout', {
        method: 'POST',
        silentOnAuthError: true,
        body: JSON.stringify({ refresh_token: refreshToken }),
      }).catch(() => {});
    }
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    setUser(null);
  }, []);

  // Khi tải lại trang: kiểm tra xem máy đã lưu access_token chưa
  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (!token) return;

    apiRequest('/auth/me', { silentOnAuthError: true })
      .then((userData) => setUser(userData))
      .catch(() => logout())
      .finally(() => setLoading(false));
  }, [logout]);

  // Đồng bộ trạng thái đăng xuất khi nhận sự kiện hết phiên từ apiRequest
  useEffect(() => {
    const onExpired = () => setUser(null);
    window.addEventListener('cview:session-expired', onExpired);
    return () => window.removeEventListener('cview:session-expired', onExpired);
  }, []);

  const login = (tokenData) => {
    localStorage.setItem('access_token', tokenData.access_token);
    localStorage.setItem('refresh_token', tokenData.refresh_token);
    return apiRequest('/auth/me').then((userData) => {
      setUser(userData);
      return userData;
    });
  };

  return (
    <AuthContext.Provider value={{ user, login, logout, isAuthenticated: !!user, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = () => useContext(AuthContext);
