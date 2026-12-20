import { apiRequest } from './api';

export async function listNotifications({ page = 1, limit = 20 } = {}) {
  return apiRequest(`/notifications?page=${page}&limit=${limit}`);
}

export async function markNotificationRead(notificationId, type) {
  const qs = type ? `?type=${encodeURIComponent(type)}` : '';
  return apiRequest(`/notifications/${notificationId}/read${qs}`, {
    method: 'PATCH',
  });
}

export async function markAllNotificationsRead() {
  return apiRequest('/notifications/read-all', {
    method: 'PATCH',
  });
}

export async function deleteNotification(notificationId, type) {
  const qs = type ? `?type=${encodeURIComponent(type)}` : '';
  return apiRequest(`/notifications/${notificationId}${qs}`, {
    method: 'DELETE',
  });
}
