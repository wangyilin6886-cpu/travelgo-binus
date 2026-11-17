// =====================================================================
// utils/admin.js —— 后台页面共用的小工具
// =====================================================================

import { ElMessage, ElMessageBox } from 'element-plus'

// 表格里的「启用」开关：
//   el-switch 用 v-model 绑定 row.is_active，客户一拨开关，row.is_active 先变，然后调用这个函数；
//   函数调后端保存新状态，失败时（例如后端拒绝）把开关拨回原来的位置，保证页面和数据库一致。
// row：表格这一行；setStatus：api/admin.js 里对应的「改状态」函数；id：这一行的编号
export async function toggleActive(row, setStatus, id) {
  try {
    await setStatus(id, row.is_active)
    ElMessage.success(row.is_active ? 'Enabled' : 'Disabled')
  } catch {
    row.is_active = !row.is_active
  }
}

// 删除前确认：弹出确认框，点确定返回 true，点取消返回 false
export async function confirmDelete(what) {
  try {
    await ElMessageBox.confirm(`Delete ${what}? This cannot be undone.`, 'Confirm delete', {
      confirmButtonText: 'Delete',
      cancelButtonText: 'Cancel',
      type: 'warning',
    })
    return true
  } catch {
    return false
  }
}
