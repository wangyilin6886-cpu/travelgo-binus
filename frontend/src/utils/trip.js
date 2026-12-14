
import { ElMessage, ElMessageBox } from 'element-plus'
import { useCartStore } from '@/stores/cart'

export async function addToTrip(kind, item, people) {
  const cart = useCartStore()

  if (!cart.canUsePeople(people)) {
    try {
      await ElMessageBox.confirm(
        `Your trip is planned for ${cart.people} traveler(s), but this item is for ${people}. ` +
          'Start a new trip with this item? The current trip will be cleared.',
        'Different number of travelers',
        { confirmButtonText: 'Start new trip', cancelButtonText: 'Keep current trip', type: 'warning' },
      )
    } catch {
      return false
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
