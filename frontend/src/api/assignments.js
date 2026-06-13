import api from './index'

export function getAssignments(params = {}) {
  return api.get('/assignments', { params })
}

export function createAssignment(data) {
  return api.post('/assignments', data)
}

export function updateAssignment(id, data) {
  return api.put(`/assignments/${id}`, data)
}

export function deleteAssignment(id) {
  return api.delete(`/assignments/${id}`)
}

export function getAssignmentSubmissions(id, params = {}) {
  return api.get(`/assignments/${id}/submissions`, { params })
}

export function importAssignmentSubmissions(id, data) {
  return api.post(`/assignments/${id}/submissions/import`, data)
}

export function batchGradeAssignment(id) {
  return api.post(`/assignments/${id}/batch-grade`)
}

export function reviewAssignmentSubmission(id, data) {
  return api.put(`/assignments/submissions/${id}/review`, data)
}

export function getAssignmentStatistics(id) {
  return api.get(`/assignments/${id}/statistics`)
}

export function getAssignmentAnalysis(id) {
  return api.get(`/assignments/${id}/analysis`)
}
