
import { ElMessage, ElMessageBox } from 'element-plus'

export async function toggleActive(row, setStatus, id) {
  try {
    await setStatus(id, row.is_active)
    ElMessage.success(row.is_active ? 'Enabled' : 'Disabled')
  } catch {
    row.is_active = !row.is_active
  }
}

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
