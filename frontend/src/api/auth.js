import api from './index'

export function login(data) {
  return api.post('/auth/login', data)
}

export function getUserInfo() {
  return api.get('/auth/me')
}
