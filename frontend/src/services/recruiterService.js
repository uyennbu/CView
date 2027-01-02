import { apiRequest, API_BASE_URL } from './api';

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

export async function deleteRecruiterJob(jobId) {
  return apiRequest(`/jobs/${jobId}`, {
    method: 'DELETE',
  });
}

export async function getRecruiterStatistics() {
  return apiRequest('/recruiter/statistics');
}

export async function getRecruiterJobStatistics(jobId, period = '14d') {
  return apiRequest(`/recruiter/jobs/${jobId}/statistics?period=${encodeURIComponent(period)}`);
}

export async function getRecruiterJobApplications(jobId) {
  return apiRequest(`/recruiter/jobs/${jobId}/applications`);
}

export async function openRecruiterApplicationResume(applicationId) {
  const res = await fetch(`${API_BASE_URL}/recruiter/applications/${applicationId}/resume`, {
    credentials: 'include',
  });
  if (!res.ok) {
    throw new Error('Không thể tải file CV của ứng viên.');
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  window.open(url, '_blank', 'noopener,noreferrer');
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}
