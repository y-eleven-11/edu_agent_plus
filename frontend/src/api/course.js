import api from './index'

export function designCourse(data) {
  return api.post('/course/design', data)
}

export function uploadDocument(file) {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/course/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export function getCourseHistory() {
  return api.get('/course/history')
}

export function getCourseDetail(id) {
  return api.get(`/course/history/${id}`)
}
