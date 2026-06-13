import api from './index'

export function getResourceCourses(params = {}) {
  return api.get('/resources/courses', { params })
}

export function createResourceCourse(data) {
  return api.post('/resources/courses', data)
}

export function updateResourceCourse(id, data) {
  return api.put(`/resources/courses/${id}`, data)
}

export function deleteResourceCourse(id) {
  return api.delete(`/resources/courses/${id}`)
}

export function getResourceChapters(params = {}) {
  return api.get('/resources/chapters', { params })
}

export function createResourceChapter(data) {
  return api.post('/resources/chapters', data)
}

export function updateResourceChapter(id, data) {
  return api.put(`/resources/chapters/${id}`, data)
}

export function deleteResourceChapter(id) {
  return api.delete(`/resources/chapters/${id}`)
}

export function getKnowledgePoints(params = {}) {
  return api.get('/resources/knowledge-points', { params })
}

export function createKnowledgePoint(data) {
  return api.post('/resources/knowledge-points', data)
}

export function updateKnowledgePoint(id, data) {
  return api.put(`/resources/knowledge-points/${id}`, data)
}

export function deleteKnowledgePoint(id) {
  return api.delete(`/resources/knowledge-points/${id}`)
}

export function getKnowledgeDocuments(params = {}) {
  return api.get('/resources/documents', { params })
}

export function getKnowledgeDocument(id) {
  return api.get(`/resources/documents/${id}`)
}

export function createKnowledgeDocument(data) {
  return api.post('/resources/documents', data)
}

export function updateKnowledgeDocument(id, data) {
  return api.put(`/resources/documents/${id}`, data)
}

export function deleteKnowledgeDocument(id) {
  return api.delete(`/resources/documents/${id}`)
}

export function uploadKnowledgeDocument(file, params = {}) {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/resources/documents/upload', formData, {
    params,
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function getLinkedResources(params = {}) {
  return api.get('/resources/linked', { params })
}

export function generateQuestionsFromKnowledge(data) {
  return api.post('/resources/generate/questions', data)
}

export function generateCoursePlanFromKnowledge(data) {
  return api.post('/resources/generate/course-plan', data)
}
