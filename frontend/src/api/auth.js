// =====================================================================
// api/auth.js —— 注册、登录、个人资料相关的接口
// 每个函数对应开发文档第 8 节「认证与个人资料」里的一个接口。
// 注释里写了请求参数和后端要返回的字段，写后端时按这里对齐。
//
// 「用户对象」在多个接口里出现，字段统一为：
//   { user_id, email, full_name, phone, role }   role 是 'customer' 或 'admin'
// =====================================================================

import http from './http'

// 登录。POST /api/auth/login
// 请求：{ email, password }
// 返回：{ access_token, token_type: 'bearer', user: 用户对象 }
// 邮箱或密码错误返回 401；账号被停用返回 403（detail 说明原因）
export const login = (email, password) => http.post('/auth/login', { email, password })

// 注册客户账号。POST /api/auth/register
// 请求：{ email, password（8–64 位）, full_name, phone（可空） }
// 返回：201 + 用户对象。邮箱已注册返回 409
export const register = (data) => http.post('/auth/register', data)

// 当前登录的用户。GET /api/auth/me
// 返回：用户对象
export const getMe = () => http.get('/auth/me')

// 修改自己的姓名和电话。PUT /api/users/me
// 请求：{ full_name, phone }
// 返回：修改后的用户对象
export const updateProfile = (data) => http.put('/users/me', data)

// 修改密码。PUT /api/users/me/password
// 请求：{ old_password, new_password }
// 返回：204（没有内容）。旧密码不对要返回 400，不能返回 401：
//   401 会被 http.js 当成「登录过期」，把用户踢回登录页。
export const changePassword = (oldPassword, newPassword) =>
  http.put('/users/me/password', { old_password: oldPassword, new_password: newPassword })
