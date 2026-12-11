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
