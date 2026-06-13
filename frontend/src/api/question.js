import api from './index'

export function generateQuestions(data) {
  return api.post('/question/generate', data)
}

export function getQuestionHistory(params = {}) {
  return api.get('/question/history', { params })
}

export function getQuestionDetail(id) {
  return api.get(`/question/history/${id}`)
}

export function updateQuestionSet(id, data) {
  return api.put(`/question/history/${id}`, data)
}

export function deleteQuestionSet(id) {
  return api.delete(`/question/history/${id}`)
}
