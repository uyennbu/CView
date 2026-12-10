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

export async function getMySavedJobs() {
  return apiRequest('/candidate/saved-jobs');
}
