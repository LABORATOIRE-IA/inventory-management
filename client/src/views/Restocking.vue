<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <!-- The slider sits outside the loading/error switch so it never unmounts mid-drag -->
    <div class="card budget-card">
      <div class="budget-heading">
        <label for="restocking-budget" class="budget-label">{{ t('restocking.budgetLabel') }}</label>
        <output for="restocking-budget" class="budget-value">{{ formatMoney(budget) }}</output>
      </div>
      <input
        id="restocking-budget"
        v-model.number="budget"
        class="budget-slider"
        type="range"
        min="0"
        :max="sliderMax"
        :step="BUDGET_STEP"
        :aria-valuetext="formatMoney(budget)"
        aria-describedby="restocking-budget-hint"
      />
      <div class="budget-scale" aria-hidden="true">
        <span>{{ formatMoney(0) }}</span>
        <span>{{ formatMoney(sliderMax) }}</span>
      </div>
      <p id="restocking-budget-hint" class="budget-hint">{{ t('restocking.budgetHint') }}</p>
    </div>

    <div v-if="loadFailed" class="error" role="alert">{{ t('restocking.loadError') }}</div>
    <div v-else-if="!recommendation" class="loading">{{ t('common.loading') }}</div>
    <div v-else :class="['results', { 'is-updating': isStale }]" :aria-busy="isStale ? 'true' : 'false'">
      <div class="summary-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.summary.budget') }}</div>
          <div class="stat-value">{{ formatMoney(recommendation.budget) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.summary.totalCost') }}</div>
          <div class="stat-value">{{ formatMoney(recommendation.total_cost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.summary.remainingBudget') }}</div>
          <div class="stat-value">{{ formatMoney(recommendation.remaining_budget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.summary.itemsCount') }}</div>
          <div class="stat-value">{{ recommendation.items.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header restock-header">
          <div class="restock-title">
            <h3 class="card-title">{{ t('restocking.recommendedItems') }} ({{ recommendation.items.length }})</h3>
            <!-- Kept in the layout (visibility only) so the header does not jump on every slider move -->
            <span :class="['updating-hint', { visible: isStale }]" aria-live="polite">
              {{ isStale ? t('restocking.updating') : '' }}
            </span>
          </div>
          <button
            type="button"
            class="place-order-button"
            :disabled="!canPlaceOrder"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="placedOrder" class="order-confirmation" role="status">
          <div>
            <strong>{{ t('restocking.orderPlaced', { orderNumber: placedOrder.order_number }) }}</strong>
            <span class="confirmation-meta">
              {{ t('restocking.expectedDelivery', { date: formatIsoDate(placedOrder.expected_delivery, currentLocale) }) }}
            </span>
          </div>
          <router-link to="/orders" class="confirmation-link">{{ t('restocking.viewOrders') }}</router-link>
        </div>
        <div v-if="submitFailed" class="error" role="alert">
          {{ submitErrorDetail || t('restocking.orderError') }}
        </div>

        <p v-if="recommendation.items.length === 0" class="empty-state">{{ t('restocking.noItems') }}</p>
        <div v-else class="table-container">
          <table class="restock-table">
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <!-- item_sku is unique per forecast line, so it is a stable key -->
              <tr v-for="line in recommendation.items" :key="line.item_sku">
                <td><strong>{{ line.item_sku }}</strong></td>
                <td>{{ translateProductName(line.item_name) }}</td>
                <td>
                  <span :class="['badge', line.trend]">{{ t(`trends.${line.trend}`) }}</span>
                </td>
                <td class="num">{{ line.quantity.toLocaleString() }}</td>
                <td class="num">{{ formatMoney(line.unit_cost, 2) }}</td>
                <td class="num"><strong>{{ formatMoney(line.line_total) }}</strong></td>
                <td class="num">{{ t('restocking.leadTimeDays', { count: line.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="recommendation.skipped.length > 0" class="skipped">
          <h4 class="skipped-title">{{ t('restocking.skippedItems') }} ({{ recommendation.skipped.length }})</h4>
          <ul class="skipped-list">
            <li v-for="line in recommendation.skipped" :key="line.item_sku" class="skipped-item">
              <span class="skipped-name">
                {{ translateProductName(line.item_name) }}
                <span class="skipped-sku">{{ line.item_sku }}</span>
              </span>
              <span class="skipped-cost">{{ formatMoney(line.line_total) }}</span>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'
import { formatIsoDate } from '../utils/date'

const DEFAULT_BUDGET = 25000
const BUDGET_STEP = 500
const DEBOUNCE_MS = 200
// Used only until the first response tells us max_budget. It must stay above
// DEFAULT_BUDGET, otherwise the browser clamps the slider's initial value.
const FALLBACK_SLIDER_MAX = 100000

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    const budget = ref(DEFAULT_BUDGET)
    const maxBudget = ref(null)
    const recommendation = ref(null)
    const loading = ref(false)
    const debouncePending = ref(false)
    const loadFailed = ref(false)

    const submitting = ref(false)
    // Budget of the last order placed, so the same order can't be sent twice.
    // Cleared as soon as the slider moves: a new budget is a deliberate new order.
    const orderedBudget = ref(null)
    const submitFailed = ref(false)
    const submitErrorDetail = ref(null)
    const placedOrder = ref(null)

    let debounceTimer = null
    // Responses can arrive out of order while the slider moves; only the
    // response to the most recent request is allowed to update the view.
    let latestRequestId = 0

    const sliderMax = computed(() => {
      if (maxBudget.value === null) return FALLBACK_SLIDER_MAX
      // Rounded up to the next 1,000 so the top of the slider covers every line
      return Math.max(Math.ceil(maxBudget.value / 1000) * 1000, BUDGET_STEP)
    })

    // True whenever the table on screen does not yet reflect the slider value
    const isStale = computed(() => {
      return debouncePending.value ||
        loading.value ||
        (recommendation.value !== null && recommendation.value.budget !== budget.value)
    })

    const canPlaceOrder = computed(() => {
      return recommendation.value !== null &&
        recommendation.value.items.length > 0 &&
        !isStale.value &&
        !loadFailed.value &&
        !submitting.value &&
        orderedBudget.value !== recommendation.value.budget
    })

    const formatMoney = (amount, decimals = 0) => {
      if (typeof amount !== 'number' || isNaN(amount)) return ''
      return decimals > 0
        ? formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)
        : formatCurrency(amount, currentCurrency.value)
    }

    const loadRecommendations = async (value) => {
      const requestId = ++latestRequestId
      loading.value = true
      try {
        const data = await api.getRestockingRecommendations(value)
        if (requestId !== latestRequestId) return
        recommendation.value = data
        maxBudget.value = data.max_budget
        loadFailed.value = false
        // A budget above the real maximum buys nothing more; pull the slider back
        if (budget.value > sliderMax.value) {
          budget.value = sliderMax.value
        }
      } catch (err) {
        if (requestId !== latestRequestId) return
        loadFailed.value = true
        console.error('Failed to load restocking recommendations:', err)
      } finally {
        if (requestId === latestRequestId) {
          loading.value = false
        }
      }
    }

    watch(budget, (value) => {
      orderedBudget.value = null
      submitFailed.value = false
      submitErrorDetail.value = null
      clearTimeout(debounceTimer)
      debouncePending.value = true
      debounceTimer = setTimeout(() => {
        debouncePending.value = false
        loadRecommendations(value)
      }, DEBOUNCE_MS)
    })

    const placeOrder = async () => {
      if (!canPlaceOrder.value) return
      submitting.value = true
      submitFailed.value = false
      submitErrorDetail.value = null
      try {
        // Send the budget of the response on screen: the server rebuilds the
        // lines from it, so the order matches exactly what the user reviewed.
        placedOrder.value = await api.createRestockingOrder(recommendation.value.budget)
        orderedBudget.value = placedOrder.value.budget
      } catch (err) {
        submitFailed.value = true
        const detail = err.response?.data?.detail
        // FastAPI validation errors return an array; only show plain messages
        submitErrorDetail.value = typeof detail === 'string' ? detail : null
        console.error('Failed to place restocking order:', err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(() => loadRecommendations(budget.value))

    onBeforeUnmount(() => {
      clearTimeout(debounceTimer)
    })

    return {
      t,
      currentLocale,
      translateProductName,
      formatIsoDate,
      formatMoney,
      BUDGET_STEP,
      budget,
      sliderMax,
      recommendation,
      loadFailed,
      isStale,
      canPlaceOrder,
      submitting,
      submitFailed,
      submitErrorDetail,
      placedOrder,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: 1.25rem 1.5rem;
}

.budget-heading {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-bottom: 0.875rem;
}

.budget-label {
  color: #64748b;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.budget-value {
  font-size: 1.75rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
  font-variant-numeric: tabular-nums;
}

.budget-slider {
  display: block;
  width: 100%;
  margin: 0;
  accent-color: #2563eb;
  cursor: pointer;
  border-radius: 999px;
  transition: opacity 0.2s ease, box-shadow 0.2s ease;
}

.budget-slider:hover {
  opacity: 0.9;
}

.budget-slider:focus {
  outline: none;
}

.budget-slider:focus-visible {
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.35);
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.375rem;
  font-size: 0.75rem;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
}

.budget-hint {
  margin-top: 0.625rem;
  font-size: 0.813rem;
  color: #64748b;
}

.results {
  transition: opacity 0.2s ease;
}

/* Dim, rather than hide, the previous results while a refresh is in flight */
.results.is-updating {
  opacity: 0.6;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1.25rem;
  margin-bottom: 1.25rem;
}

.summary-grid .stat-value {
  font-size: 1.875rem;
  font-variant-numeric: tabular-nums;
}

.restock-header {
  flex-wrap: wrap;
  gap: 0.75rem;
}

.restock-title {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.updating-hint {
  font-size: 0.813rem;
  color: #64748b;
  visibility: hidden;
}

.updating-hint.visible {
  visibility: visible;
}

.place-order-button {
  padding: 0.625rem 1.25rem;
  border: none;
  border-radius: 8px;
  background: #2563eb;
  color: white;
  font-size: 0.875rem;
  font-weight: 600;
  font-family: inherit;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease, opacity 0.2s ease;
}

.place-order-button:hover:not(:disabled) {
  background: #1d4ed8;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
}

.place-order-button:focus {
  outline: none;
}

.place-order-button:focus-visible {
  box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.35);
}

.place-order-button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.order-confirmation {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  padding: 0.875rem 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  font-size: 0.938rem;
}

.confirmation-meta {
  display: block;
  margin-top: 0.25rem;
  font-size: 0.813rem;
  color: #047857;
}

.confirmation-link {
  color: #065f46;
  font-weight: 600;
  font-size: 0.875rem;
  text-decoration: none;
  padding: 0.375rem 0.75rem;
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.7);
  transition: box-shadow 0.2s ease, background 0.2s ease;
}

.confirmation-link:hover {
  background: white;
  box-shadow: 0 2px 8px rgba(6, 95, 70, 0.12);
}

.confirmation-link:focus {
  outline: none;
}

.confirmation-link:focus-visible {
  box-shadow: 0 0 0 3px rgba(5, 150, 105, 0.4);
}

.empty-state {
  padding: 2rem 1rem;
  text-align: center;
  color: #64748b;
  font-size: 0.938rem;
}

/* Wide enough to stay legible; .table-container scrolls it on narrow screens */
.restock-table {
  min-width: 760px;
}

.restock-table .num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.restock-table td,
.restock-table th {
  white-space: nowrap;
}

.skipped {
  margin-top: 1.25rem;
  padding-top: 1rem;
  border-top: 1px solid #e2e8f0;
}

.skipped-title {
  font-size: 0.813rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 0.5rem;
}

.skipped-list {
  list-style: none;
}

.skipped-item {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.375rem 0;
  font-size: 0.875rem;
  color: #64748b;
}

.skipped-sku {
  margin-left: 0.5rem;
  white-space: nowrap;
  font-size: 0.75rem;
  color: #94a3b8;
}

.skipped-cost {
  flex-shrink: 0;
  font-variant-numeric: tabular-nums;
}

@media (max-width: 640px) {
  .budget-card {
    padding: 1rem;
  }

  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.75rem;
  }

  .summary-grid .stat-card {
    padding: 0.875rem;
  }

  .summary-grid .stat-label {
    font-size: 0.75rem;
  }

  .summary-grid .stat-value {
    font-size: 1.25rem;
  }

  .place-order-button {
    width: 100%;
  }
}
</style>
