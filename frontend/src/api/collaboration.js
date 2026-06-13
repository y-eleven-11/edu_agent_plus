import api from './index'

export function getClasses(params = {}) {
  return api.get('/collaboration/classes', { params })
}

export function createClass(data) {
  return api.post('/collaboration/classes', data)
}

export function updateClass(id, data) {
  return api.put(`/collaboration/classes/${id}`, data)
}

export function deleteClass(id) {
  return api.delete(`/collaboration/classes/${id}`)
}

export function getClassStudents(id, params = {}) {
  return api.get(`/collaboration/classes/${id}/students`, { params })
}

export function createClassStudent(id, data) {
  return api.post(`/collaboration/classes/${id}/students`, data)
}

export function updateClassStudent(id, data) {
  return api.put(`/collaboration/students/${id}`, data)
}

export function getClassAssignments(id) {
  return api.get(`/collaboration/classes/${id}/assignments`)
}

export function publishAssignmentToClass(classId, assignmentId) {
  return api.post(`/collaboration/classes/${classId}/assignments`, { assignment_id: assignmentId })
}

export function getClassDashboard(id) {
  return api.get(`/collaboration/classes/${id}/dashboard`)
}

export function getStudentProfile() {
  return api.get('/collaboration/student/me')
}

export function getStudentAssignments() {
  return api.get('/collaboration/student/assignments')
}

export function submitStudentAssignment(id, data) {
  return api.post(`/collaboration/student/assignments/${id}/submit`, data)
}

export function getStudentSubmissions() {
  return api.get('/collaboration/student/submissions')
}

export function getStudentRecommendations() {
  return api.get('/collaboration/student/recommendations')
}
