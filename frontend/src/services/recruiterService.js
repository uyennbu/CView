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

export async function setApplicationPotential(applicationId, isPotential) {
  return apiRequest(`/recruiter/applications/${applicationId}/potential`, {
    method: 'PATCH',
    body: JSON.stringify({ is_potential: Boolean(isPotential) }),
  });
}

export async function openRecruiterApplicationResume(applicationId) {
  const previewWindow = window.open('', '_blank');
  if (previewWindow) {
    previewWindow.opener = null;
  }
  try {
    const res = await fetch(`${API_BASE_URL}/recruiter/applications/${applicationId}/resume`, {
      credentials: 'include',
    });
    if (!res.ok) {
      let detail = 'Không thể tải file CV của ứng viên.';
      if (res.status === 404) {
        detail = 'File CV không tồn tại trên hệ thống lưu trữ.';
      }
      try {
        const errData = await res.json();
        if (typeof errData?.detail === 'string' && errData.detail.trim()) {
          detail = errData.detail;
        }
      } catch {
        // Ignore JSON parse error
      }
      throw new Error(detail);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    if (previewWindow && !previewWindow.closed) {
      previewWindow.location.href = url;
    } else {
      const link = document.createElement('a');
      link.href = url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      document.body.appendChild(link);
      link.click();
      link.remove();
    }
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  } catch (err) {
    if (previewWindow && !previewWindow.closed) {
      previewWindow.close();
    }
    throw err;
  }
}
