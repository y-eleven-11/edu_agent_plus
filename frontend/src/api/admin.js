import api from './index'

export function getUsers(params = {}) {
  return api.get('/admin/users', { params })
}

export function createUser(data) {
  return api.post('/admin/users', data)
}

export function updateUser(id, data) {
  return api.put(`/admin/users/${id}`, data)
}

export function deactivateUser(id) {
  return api.delete(`/admin/users/${id}`)
}
