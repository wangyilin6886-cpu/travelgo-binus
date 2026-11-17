// =====================================================================
// utils/trip.js —— 「加入行程」的公共逻辑
// 机票搜索页、酒店详情页、套餐详情页都有「加入行程」按钮，做的事情一样：
//   1. 人数和购物车里已有的不一致时，弹窗问客户要不要清空购物车、按新人数重新开始；
//   2. 加进购物车，成功或重复都给出提示。
// 写成一个函数放在这里，三个页面都调用它，不用各写一遍。
// =====================================================================

import { ElMessage, ElMessageBox } from 'element-plus'
import { useCartStore } from '@/stores/cart'

// kind：'flights' / 'hotels' / 'packages'；item：要加入的项目；people：这一项的人数
// 返回 true 表示已经加进购物车
export async function addToTrip(kind, item, people) {
  const cart = useCartStore()

  // 人数对不上：一个订单的旅客必须走完全部行程，不能混在一起
  if (!cart.canUsePeople(people)) {
    try {
      // ElMessageBox.confirm 弹出确认框：点确定继续往下执行，点取消会抛出异常
      await ElMessageBox.confirm(
        `Your trip is planned for ${cart.people} traveler(s), but this item is for ${people}. ` +
          'Start a new trip with this item? The current trip will be cleared.',
        'Different number of travelers',
        { confirmButtonText: 'Start new trip', cancelButtonText: 'Keep current trip', type: 'warning' },
      )
    } catch {
      return false // 客户点了取消，什么也不做
    }
    cart.clear()
  }

  if (!cart.add(kind, item, people)) {
    ElMessage.warning('This item is already in your trip')
    return false
  }
  ElMessage.success('Added to your trip')
  return true
}
