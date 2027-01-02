import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiRequest } from '../services/api';

const AuthContext = createContext();
const CHATBOT_STORAGE_PREFIX = 'cview_chatbot_history_';

function clearChatbotHistory() {
  try {
    const keysToRemove = [];
    for (let i = 0; i < sessionStorage.length; i += 1) {
      const key = sessionStorage.key(i);
      if (key && key.startsWith(CHATBOT_STORAGE_PREFIX)) {
        keysToRemove.push(key);
      }
    }
    keysToRemove.forEach((key) => sessionStorage.removeItem(key));
  } catch {
    // Bỏ qua nếu trình duyệt chặn sessionStorage
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    apiRequest('/auth/logout', {
      method: 'POST',
      silentOnAuthError: true,
    }).catch(() => {});
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    clearChatbotHistory();
    setUser(null);
  }, []);

  // Khi tải lại trang: xác thực phiên qua HttpOnly cookie (/auth/me)
  useEffect(() => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');

    apiRequest('/auth/me', { silentOnAuthError: true })
      .then((userData) => setUser(userData))
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  // Đồng bộ trạng thái đăng xuất khi nhận sự kiện hết phiên từ apiRequest
  useEffect(() => {
    const onExpired = () => {
      clearChatbotHistory();
      setUser(null);
    };
    window.addEventListener('cview:session-expired', onExpired);
    return () => window.removeEventListener('cview:session-expired', onExpired);
  }, []);

  const login = () => {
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