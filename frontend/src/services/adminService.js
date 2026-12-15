import { apiRequest } from './api';

export async function getAdminStatistics(params = {}) {
  const qs = new URLSearchParams();
  if (params.queue_limit) qs.set('queue_limit', String(params.queue_limit));
  if (params.sla_hours) qs.set('sla_hours', String(params.sla_hours));
  const query = qs.toString();
  return apiRequest(`/statistics/admin${query ? `?${query}` : ''}`);
}

export async function getPendingModerationJobs(page = 1, limit = 10) {
  return apiRequest(`/jobs/moderation/pending?page=${page}&limit=${limit}`);
}

export async function moderateJobPost(jobId, payload) {
  return apiRequest(`/jobs/${jobId}/moderation`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export async function getAdminModerationStats({ days = 30, sla_hours = 24 } = {}) {
  const qs = new URLSearchParams();
  if (days !== null && days !== undefined) qs.set('days', String(days));
  if (sla_hours) qs.set('sla_hours', String(sla_hours));
  const query = qs.toString();
  return apiRequest(`/statistics/admin/moderation${query ? `?${query}` : ''}`);
}
