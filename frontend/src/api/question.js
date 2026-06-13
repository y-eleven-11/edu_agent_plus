import api from './index'

export function generateQuestions(data) {
  return api.post('/question/generate', data)
}

export function getQuestionHistory() {
  return api.get('/question/history')
}

export function getQuestionDetail(id) {
  return api.get(`/question/history/${id}`)
}
