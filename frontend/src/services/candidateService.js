import { apiRequest } from './api';

export async function getMyCandidateProfile() {
  return apiRequest('/candidate/profile');
}

export async function updateMyCandidateProfile(payload) {
  return apiRequest('/candidate/profile', {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

export async function getMySavedJobs({ page = 1, limit = 10 } = {}) {
  return apiRequest(`/candidate/saved-jobs?page=${page}&limit=${limit}`);
}

export async function getMyApplications({ page = 1, limit = 50 } = {}) {
  return apiRequest(`/candidate/applications?page=${page}&limit=${limit}`);
}

export async function saveJob(jobId) {
  return apiRequest(`/jobs/${jobId}/save`, {
    method: 'POST',
  });
}

export async function unsaveJob(jobId) {
  return apiRequest(`/jobs/${jobId}/save`, {
    method: 'DELETE',
  });
}
