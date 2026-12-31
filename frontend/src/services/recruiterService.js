import { apiRequest } from './api';

export async function getMyRecruiterProfile() {
  return apiRequest('/recruiter/profile');
}

export async function updateMyRecruiterProfile(payload) {
  return apiRequest('/recruiter/profile', {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

export async function getMyRecruiterJobs({ page = 1, limit = 100 } = {}) {
  return apiRequest(`/jobs/my-jobs?page=${page}&limit=${limit}`);
}

export async function getRecruiterStatistics() {
  return apiRequest('/recruiter/statistics');
}

export async function getRecruiterJobStatistics(jobId, period = '14d') {
  return apiRequest(`/recruiter/jobs/${jobId}/statistics?period=${encodeURIComponent(period)}`);
}
