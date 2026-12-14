<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Calendar, Suitcase } from '@element-plus/icons-vue'
import { getBooking, createReview } from '@/api/bookings'
import { formatDate } from '@/utils/format'

const route = useRoute()
const router = useRouter()

const booking = ref(null)
const loading = ref(true)
const submitting = ref(false)
const form = reactive({ rating: 0, comment: '' })

const item = computed(() => booking.value?.packages.find((p) => p.package_id === Number(route.params.packageId)))

onMounted(async () => {
  try {
    booking.value = await getBooking(route.params.id)
  } finally {
    loading.value = false
  }
})

const back = () => router.push(`/my-bookings/${route.params.id}`)

async function submit() {
  if (!form.rating) {
    ElMessage.warning('Please choose a star rating')
    return
  }
  submitting.value = true
  try {
    await createReview({ package_id: item.value.package_id, rating: form.rating, comment: form.comment.trim() || null })
    ElMessage.success('Thank you for your review!')
    back()
  } catch {
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="page narrow">
    <a href="#" class="back" @click.prevent="back"><el-icon><ArrowLeft /></el-icon>Back to booking</a>
    <h1 class="page-title">How was your trip?</h1>
    <p class="page-sub">Your review helps other travelers choose the right tour.</p>

    <div v-if="loading" class="skeleton card-skeleton" />

    <section v-else-if="item" class="card surface">
      <div class="trip">
        <span class="icon-circle big"><el-icon><Suitcase /></el-icon></span>
        <div>
          <h3>{{ item.title }}</h3>
          <span class="muted"><el-icon><Calendar /></el-icon> {{ formatDate(item.start_date) }} – {{ formatDate(item.end_date) }}</span>
        </div>
      </div>

      <el-alert
        v-if="!item.can_review"
        type="info"
        :closable="false"
        show-icon
        title="You can review this package once the trip is completed, and only once."
      />

      <el-form v-else label-position="top" @submit.prevent="submit">
        <el-form-item label="Your rating">
          <el-rate
            v-model="form.rating"
            show-text
            :texts="['Poor', 'Fair', 'Good', 'Very good', 'Excellent']"
            size="large"
            class="big-rate"
          />
        </el-form-item>
        <el-form-item label="Your review (optional)">
          <el-input
            v-model="form.comment"
            type="textarea"
            :rows="6"
            maxlength="1000"
            show-word-limit
            placeholder="What did you like? What could be better?"
          />
        </el-form-item>
        <el-button type="primary" round size="large" native-type="submit" :loading="submitting">Submit review</el-button>
      </el-form>
    </section>

    <el-empty v-else description="This package is not part of the booking" />
  </div>
</template>

<style scoped>
.narrow {
  max-width: 720px;
}
.back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 14px;
  font-weight: 600;
}
.card-skeleton {
  height: 320px;
}
.card {
  padding: 24px 26px;
}
.trip {
  display: flex;
  align-items: center;
  gap: 14px;
  padding-bottom: 18px;
  margin-bottom: 18px;
  border-bottom: 1px solid var(--tg-border);
}
.trip h3 {
  margin: 0 0 2px;
  font-size: 18px;
}
.trip .muted {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.big-rate {
  --el-rate-icon-size: 30px;
  height: 40px;
}
</style>
