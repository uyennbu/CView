import { apiRequest } from './api';

export async function uploadResume(file, title) {
  const formData = new FormData();
  formData.append('file', file);
  if (title) {
    formData.append('title', title);
  }
  return apiRequest('/resumes/upload', {
    method: 'POST',
    body: formData,
  });
}

export async function analyzeResume(resumeId, targets = {}) {
  return apiRequest('/resumes/analyze', {
    method: 'POST',
    body: JSON.stringify({
      resume_id: resumeId,
      top_k: targets.top_k || 20,
      ...(targets.target_position_title ? { target_position_title: targets.target_position_title } : {}),
      ...(targets.target_city ? { target_city: targets.target_city } : {}),
      ...(targets.target_domain_id ? { target_domain_id: targets.target_domain_id } : {}),
      ...(targets.target_job_type ? { target_job_type: targets.target_job_type } : {}),
      ...(targets.target_workplace_type ? { target_workplace_type: targets.target_workplace_type } : {}),
      ...(targets.target_min_salary ? { target_min_salary: targets.target_min_salary } : {}),
      ...(targets.target_experience_years !== undefined && targets.target_experience_years !== null
        ? { target_experience_years: targets.target_experience_years }
        : {}),
      ...(targets.time_range ? { time_range: targets.time_range } : {}),
    }),
  });
}

export async function explainMatchedJob(analysisId, jobPostId) {
  return apiRequest(`/resumes/analyses/${analysisId}/jobs/${jobPostId}/explain`, {
    method: 'POST',
  });
}

export async function listMyResumes({ page = 1, limit = 10 } = {}) {
  return apiRequest(`/resumes?page=${page}&limit=${limit}`);
}

export async function listMyAnalyses({ page = 1, limit = 10 } = {}) {
  return apiRequest(`/resumes/analyses?page=${page}&limit=${limit}`);
}

export async function getJobDetail(jobPostId) {
  return apiRequest(`/jobs/${jobPostId}`);
}
