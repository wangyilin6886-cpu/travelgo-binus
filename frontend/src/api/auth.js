
import http from './http'

export const login = (email, password) => http.post('/auth/login', { email, password })

export const register = (data) => http.post('/auth/register', data)

export const getMe = () => http.get('/auth/me')

export const updateProfile = (data) => http.put('/users/me', data)

export const changePassword = (oldPassword, newPassword) =>
  http.put('/users/me/password', { old_password: oldPassword, new_password: newPassword })
