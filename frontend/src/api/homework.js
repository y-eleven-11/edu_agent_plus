import api from './index'

export function gradeHomework(data) {
  return api.post('/homework/grade', data)
}

export function getGradeHistory() {
  return api.get('/homework/history')
}

export function getGradeDetail(id) {
  return api.get(`/homework/history/${id}`)
}

export function getReviewTasks(status) {
  return api.get('/homework/review/tasks', {
    params: status ? { status } : {}
  })
}

export function confirmGrade(threadId, data) {
  return api.post('/homework/review', {
    thread_id: threadId,
    action: data.action || 'modify',
    new_score: data.score,
    feedback: data.comment,
  })
}
