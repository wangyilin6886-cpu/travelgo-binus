<script setup>
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Check, Delete, Lock, OfficeBuilding, Suitcase } from '@element-plus/icons-vue'
import PlaneIcon from '@/components/PlaneIcon.vue'
import PriceTag from '@/components/PriceTag.vue'
import PayCountdown from '@/components/PayCountdown.vue'
import PaymentMethods from '@/components/PaymentMethods.vue'
import { useCartStore } from '@/stores/cart'
import { useAuthStore } from '@/stores/auth'
import { createBooking, payBooking } from '@/api/bookings'
import { dayMonth, formatDate, formatTime, isNotPastDate, money, plural } from '@/utils/format'

const router = useRouter()
const cart = useCartStore()
const auth = useAuthStore()

const step = ref(0)
const STEPS = ['Review trip', 'Travelers', 'Payment']

const travelerModel = reactive({
  travelers: Array.from({ length: cart.people || 1 }, (_, i) => ({
    full_name: i === 0 ? auth.user?.full_name || '' : '',
    passport_no: '',
    date_of_birth: '',
  })),
})
const travelersForm = ref()

const payment = reactive({ method: 'card', simulateFailure: false })
const paying = ref(false)

const booking = ref(null)

const snapshot = ref(null)
const trip = computed(
  () => snapshot.value || { people: cart.people, flights: cart.flights, hotels: cart.hotels, packages: cart.packages },
)

const summaryItems = computed(() => [
  ...trip.value.flights.map((f) => ({
    key: `f${f.flight_id}`,
    icon: PlaneIcon,
    title: `${f.origin} → ${f.destination}`,
    sub: `${f.airline} ${f.flight_no} · ${dayMonth(f.depart_time)}`,
    amount: f.price * trip.value.people,
  })),
  ...trip.value.hotels.map((h) => ({
    key: `h${h.room_type_id}-${h.check_in}`,
    icon: OfficeBuilding,
    title: h.hotel_name,
    sub: `${h.room_name} × ${h.num_rooms} · ${plural(h.nights, 'night')}`,
    amount: h.price_per_night * h.nights * h.num_rooms,
  })),
  ...trip.value.packages.map((p) => ({
    key: `p${p.schedule_id}`,
    icon: Suitcase,
    title: p.title,
    sub: `${dayMonth(p.start_date)} – ${dayMonth(p.end_date)}`,
    amount: p.price * trip.value.people,
  })),
])
const estimate = computed(() => summaryItems.value.reduce((sum, x) => sum + x.amount, 0))

const isEmpty = computed(() => cart.count === 0 && !booking.value)

const rules = {
  full_name: [
    { required: true, message: 'Required', trigger: 'blur' },
    { min: 2, max: 100, message: '2 to 100 characters', trigger: 'blur' },
  ],
  passport_no: [
    { required: true, message: 'Required', trigger: 'blur' },
    { min: 5, max: 20, message: '5 to 20 characters', trigger: 'blur' },
  ],
  date_of_birth: [{ required: true, message: 'Required', trigger: 'change' }],
}

async function travelersNext() {
  try {
    await travelersForm.value.validate()
  } catch {
    return
  }
  const passports = travelerModel.travelers.map((t) => t.passport_no.trim().toUpperCase())
  if (new Set(passports).size !== passports.length) {
    ElMessage.warning('Each traveler needs a different passport number')
    return
  }
  step.value = 2
}

async function pay() {
  paying.value = true
  try {
    if (!booking.value) {
      const list = travelerModel.travelers.map((t) => ({
        full_name: t.full_name.trim(),
        passport_no: t.passport_no.trim().toUpperCase(),
        date_of_birth: t.date_of_birth,
      }))
      booking.value = await createBooking(cart.toRequest(list))
      snapshot.value = JSON.parse(JSON.stringify(trip.value))
      cart.clear()
    }
    const result = await payBooking(booking.value.booking_id, payment.method, payment.simulateFailure ? 'failed' : 'success')
    booking.value = result
    if (result.status === 'confirmed') {
      ElMessage.success(`Payment successful. Booking ${result.booking_code} is confirmed.`)
      router.push(`/my-bookings/${result.booking_id}`)
    } else {
      ElMessage.error('Payment failed. Your booking is saved; you can try again.')
    }
  } catch {
  } finally {
    paying.value = false
  }
}
</script>

<template>
  <div class="page">
    <h1 class="page-title">Checkout</h1>
    <p class="page-sub">Review your trip, add traveler details and pay once for everything.</p>

    <div v-if="isEmpty" class="surface empty-box">
      <el-empty description="Your trip is empty. Add a flight, a hotel or a tour package to get started.">
        <el-button type="primary" round @click="router.push('/flights')">Find flights</el-button>
        <el-button round @click="router.push('/hotels')">Find hotels</el-button>
        <el-button round @click="router.push('/packages')">Browse packages</el-button>
      </el-empty>
    </div>

    <template v-else>
      <ol class="steps">
        <li v-for="(s, i) in STEPS" :key="s" :class="{ done: step > i, current: step === i }">
          <span class="step-no">
            <el-icon v-if="step > i"><Check /></el-icon>
            <template v-else>{{ i + 1 }}</template>
          </span>
          <span class="step-label">{{ s }}</span>
        </li>
      </ol>

      <div class="layout">
        <div class="main">
          <section v-if="step === 0" class="card surface">
            <h3>Your trip</h3>
            <p class="muted">Everything below is booked for <strong>{{ plural(cart.people, 'traveler') }}</strong>.</p>

            <div v-for="(f, i) in cart.flights" :key="f.flight_id" class="item">
              <span class="icon-circle"><el-icon><PlaneIcon /></el-icon></span>
              <div class="item-main">
                <strong>{{ f.airline }} {{ f.flight_no }} · {{ f.origin }} → {{ f.destination }}</strong>
                <div class="muted">{{ formatTime(f.depart_time) }} – {{ formatTime(f.arrive_time) }}</div>
              </div>
              <div class="item-amount">
                <span class="muted small">{{ money(f.price) }} × {{ cart.people }}</span>
                <strong>{{ money(f.price * cart.people) }}</strong>
              </div>
              <el-button :icon="Delete" circle text type="danger" title="Remove" aria-label="Remove" @click="cart.remove('flights', i)" />
            </div>

            <div v-for="(h, i) in cart.hotels" :key="`${h.room_type_id}-${h.check_in}`" class="item">
              <span class="icon-circle"><el-icon><OfficeBuilding /></el-icon></span>
              <div class="item-main">
                <strong>{{ h.hotel_name }} · {{ h.room_name }} × {{ h.num_rooms }}</strong>
                <div class="muted">{{ formatDate(h.check_in) }} – {{ formatDate(h.check_out) }} ({{ plural(h.nights, 'night') }})</div>
                <div v-if="h.capacity * h.num_rooms < cart.people" class="danger-text small">
                  These rooms sleep {{ h.capacity * h.num_rooms }}, but your trip has {{ cart.people }} travelers
                </div>
              </div>
              <div class="item-amount">
                <span class="muted small">{{ money(h.price_per_night) }} × {{ h.nights }} × {{ h.num_rooms }}</span>
                <strong>{{ money(h.price_per_night * h.nights * h.num_rooms) }}</strong>
              </div>
              <el-button :icon="Delete" circle text type="danger" title="Remove" aria-label="Remove" @click="cart.remove('hotels', i)" />
            </div>

            <div v-for="(p, i) in cart.packages" :key="p.schedule_id" class="item">
              <span class="icon-circle"><el-icon><Suitcase /></el-icon></span>
              <div class="item-main">
                <strong>{{ p.title }}</strong>
                <div class="muted">{{ formatDate(p.start_date) }} – {{ formatDate(p.end_date) }}</div>
              </div>
              <div class="item-amount">
                <span class="muted small">{{ money(p.price) }} × {{ cart.people }}</span>
                <strong>{{ money(p.price * cart.people) }}</strong>
              </div>
              <el-button :icon="Delete" circle text type="danger" title="Remove" aria-label="Remove" @click="cart.remove('packages', i)" />
            </div>

            <div class="actions">
              <el-button round @click="router.push('/flights')">Add more</el-button>
              <el-button type="primary" round :disabled="!cart.count" @click="step = 1">Continue</el-button>
            </div>
          </section>

          <section v-if="step === 1" class="card surface">
            <h3>Traveler details</h3>
            <p class="muted">Enter the details exactly as they appear on each passport.</p>
            <el-form ref="travelersForm" :model="travelerModel" label-position="top">
              <div v-for="(t, i) in travelerModel.travelers" :key="i" class="traveler">
                <div class="traveler-head">
                  <span class="traveler-no">{{ i + 1 }}</span>
                  <strong>Traveler {{ i + 1 }}</strong>
                  <span v-if="i === 0" class="chip blue">Lead traveler</span>
                </div>
                <div class="traveler-fields">
                  <el-form-item label="Full name" :prop="`travelers.${i}.full_name`" :rules="rules.full_name">
                    <el-input v-model="t.full_name" />
                  </el-form-item>
                  <el-form-item label="Passport number" :prop="`travelers.${i}.passport_no`" :rules="rules.passport_no">
                    <el-input v-model="t.passport_no" />
                  </el-form-item>
                  <el-form-item label="Date of birth" :prop="`travelers.${i}.date_of_birth`" :rules="rules.date_of_birth">
                    <el-date-picker
                      v-model="t.date_of_birth"
                      type="date"
                      value-format="YYYY-MM-DD"
                      format="DD MMM YYYY"
                      :disabled-date="isNotPastDate"
                      placeholder="Pick a date"
                      style="width: 100%"
                    />
                  </el-form-item>
                </div>
              </div>
            </el-form>
            <div class="actions">
              <el-button round @click="step = 0">Back</el-button>
              <el-button type="primary" round @click="travelersNext">Continue to payment</el-button>
            </div>
          </section>

          <section v-if="step === 2" class="card surface">
            <h3>Payment</h3>
            <PayCountdown v-if="booking" :created-at="booking.created_at" class="countdown" />
            <p v-else class="muted">Your booking is created when you click Pay. Unpaid bookings are cancelled after 30 minutes.</p>

            <PaymentMethods v-model="payment.method" class="methods" />

            <div class="simulate">
              <el-switch v-model="payment.simulateFailure" />
              <span>Simulate a failed payment <span class="muted">(demo)</span></span>
            </div>

            <div class="actions">
              <el-button round :disabled="!!booking" @click="step = 1">Back</el-button>
              <el-button type="primary" round size="large" :icon="Lock" :loading="paying" @click="pay">
                Pay {{ money(booking ? booking.total_amount : estimate) }}
              </el-button>
            </div>
          </section>
        </div>

        <aside class="summary surface">
          <div class="summary-head">
            <h3>Trip summary</h3>
            <span class="chip blue">{{ plural(trip.people, 'traveler') }}</span>
          </div>
          <div v-for="x in summaryItems" :key="x.key" class="summary-item">
            <el-icon class="summary-icon"><component :is="x.icon" /></el-icon>
            <div class="summary-main">
              <strong>{{ x.title }}</strong>
              <span class="muted">{{ x.sub }}</span>
            </div>
            <span class="summary-amount">{{ money(x.amount) }}</span>
          </div>
          <div class="summary-total">
            <span>{{ booking ? 'Total' : 'Estimated total' }}</span>
            <PriceTag :value="booking ? booking.total_amount : estimate" size="lg" />
          </div>
          <p v-if="booking" class="muted">Booking <strong>{{ booking.booking_code }}</strong> · waiting for payment</p>
          <p v-else class="muted">The final price is confirmed when you pay.</p>
        </aside>
      </div>
    </template>
  </div>
</template>

<style scoped>
.empty-box {
  padding: 8px 0;
}

.steps {
  list-style: none;
  margin: 0 0 20px;
  padding: 0;
  display: flex;
  align-items: center;
}
.steps li {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  color: var(--tg-text-light);
  font-weight: 600;
}
.steps li:last-child {
  flex: 0 0 auto;
}
.steps li:not(:last-child)::after {
  content: '';
  flex: 1;
  height: 2px;
  margin: 0 12px;
  background: var(--tg-border);
}
.steps li.done::after {
  background: var(--tg-primary);
}
.step-no {
  width: 30px;
  height: 30px;
  flex-shrink: 0;
  border-radius: 50%;
  border: 2px solid var(--tg-border);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  background: #fff;
}
.steps li.current {
  color: var(--tg-text);
}
.steps li.current .step-no {
  border-color: var(--tg-primary);
  color: var(--tg-primary);
}
.steps li.done {
  color: var(--tg-text);
}
.steps li.done .step-no {
  border-color: transparent;
  background: var(--tg-gradient);
  color: #fff;
}

.layout {
  display: grid;
  grid-template-columns: 1fr 340px;
  gap: 20px;
  align-items: start;
}
.main {
  min-width: 0;
}
.card {
  padding: 22px 24px;
}
.card h3 {
  margin: 0 0 4px;
  font-size: 18px;
}

.item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 0;
  border-bottom: 1px solid var(--tg-border);
}
.item-main {
  flex: 1;
  min-width: 0;
}
.item-amount {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  white-space: nowrap;
}
.actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 22px;
}

.traveler {
  padding: 16px 0 4px;
  border-bottom: 1px solid var(--tg-border);
}
.traveler-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}
.traveler-no {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: var(--tg-primary-soft);
  color: var(--tg-primary);
  font-weight: 800;
  font-size: 12px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.traveler-fields {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 0 16px;
}

.countdown {
  margin: 12px 0 4px;
}
.methods {
  margin-top: 16px;
}
.simulate {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 20px;
}

.summary {
  position: sticky;
  top: calc(var(--tg-header-height) + 16px);
  padding: 20px;
  box-shadow: var(--tg-shadow);
}
.summary-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.summary-head h3 {
  margin: 0;
  font-size: 17px;
}
.summary-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px dashed var(--tg-border);
}
.summary-icon {
  margin-top: 3px;
  color: var(--tg-primary);
}
.summary-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.summary-main strong {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.summary-amount {
  font-weight: 600;
  white-space: nowrap;
}
.summary-total {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin: 16px 0 6px;
}

@media (max-width: 900px) {
  .layout {
    grid-template-columns: 1fr;
  }
  .summary {
    position: static;
    order: -1;
  }
  .step-label {
    display: none;
  }
}
</style>
