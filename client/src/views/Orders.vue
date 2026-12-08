<template>
  <div class="orders">
    <div class="page-header">
      <h2>{{ t('orders.title') }}</h2>
      <p>{{ t('orders.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card success">
          <div class="stat-label">{{ t('status.delivered') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Delivered').length }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('status.shipped') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Shipped').length }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('status.processing') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Processing').length }}</div>
        </div>
        <div class="stat-card danger">
          <div class="stat-label">{{ t('status.backordered') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Backordered').length }}</div>
        </div>
      </div>

      <!-- Loaded and rendered independently so a failure here never hides the main orders table -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('orders.submittedOrders') }} ({{ restockingOrders.length }})</h3>
        </div>
        <div v-if="restockingLoading" class="loading">{{ t('common.loading') }}</div>
        <div v-else-if="restockingError" class="error" role="alert">{{ t('orders.submittedOrdersError') }}</div>
        <p v-else-if="restockingOrders.length === 0" class="submitted-empty">{{ t('orders.noSubmittedOrders') }}</p>
        <div v-else class="table-container">
          <table class="submitted-table">
            <thead>
              <tr>
                <th>{{ t('orders.submittedTable.orderNumber') }}</th>
                <th>{{ t('orders.submittedTable.submittedDate') }}</th>
                <th class="num">{{ t('orders.submittedTable.items') }}</th>
                <th class="num">{{ t('orders.submittedTable.totalCost') }}</th>
                <th class="num">{{ t('orders.submittedTable.leadTime') }}</th>
                <th>{{ t('orders.submittedTable.expectedDelivery') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="order in restockingOrders" :key="order.id">
                <td><strong>{{ order.order_number }}</strong></td>
                <td>{{ formatIsoDate(order.created_date, currentLocale) }}</td>
                <td class="num">{{ t('orders.itemsCount', { count: order.items.length }) }}</td>
                <td class="num"><strong>{{ formatCurrencyWithDecimals(order.total_cost, currentCurrency, 2) }}</strong></td>
                <td class="num">{{ t('orders.leadTimeDays', { count: order.lead_time_days }) }}</td>
                <td>{{ formatIsoDate(order.expected_delivery, currentLocale) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('orders.allOrders') }} ({{ orders.length }})</h3>
        </div>
        <div class="table-container">
          <table class="orders-table">
            <thead>
              <tr>
                <th class="col-order-number">{{ t('orders.table.orderNumber') }}</th>
                <th class="col-customer">{{ t('orders.table.customer') }}</th>
                <th class="col-items">{{ t('orders.table.items') }}</th>
                <th class="col-status">{{ t('orders.table.status') }}</th>
                <th class="col-date">{{ t('orders.table.orderDate') }}</th>
                <th class="col-date">{{ t('orders.table.expectedDelivery') }}</th>
                <th class="col-value num">{{ t('orders.table.totalValue') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="order in orders" :key="order.id">
                <td class="col-order-number"><strong>{{ order.order_number }}</strong></td>
                <td class="col-customer">{{ translateCustomerName(order.customer) }}</td>
                <td class="col-items">
                  <details class="items-details">
                    <summary class="items-summary">
                      {{ t('orders.itemsCount', { count: order.items.length }) }}
                    </summary>
                    <div class="items-dropdown">
                      <div v-for="(item, idx) in order.items" :key="idx" class="item-entry">
                        <span class="item-name">{{ translateProductName(item.name) }}</span>
                        <span class="item-meta">{{ t('orders.quantity') }}: {{ item.quantity }} @ {{ formatCurrencyWithDecimals(item.unit_price, currentCurrency, 2) }}</span>
                      </div>
                    </div>
                  </details>
                </td>
                <td class="col-status">
                  <span :class="['badge', getOrderStatusClass(order.status)]">
                    {{ t(`status.${order.status.toLowerCase()}`) }}
                  </span>
                </td>
                <td class="col-date">{{ formatDate(order.order_date) }}</td>
                <td class="col-date">{{ formatDate(order.expected_delivery) }}</td>
                <td class="col-value num"><strong>{{ formatCurrencyWithDecimals(order.total_value, currentCurrency, 2) }}</strong></td>
              </tr>
            </tbody>
          </table>
          <div v-if="orders.length === 0" class="empty-state">{{ t('orders.description') }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, watch } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
// One shared formatter for every amount: a fixed locale (en-US / ja-JP) and 2 decimals,
// instead of toLocaleString() which follows the browser locale and drops trailing zeros
import { formatCurrencyWithDecimals } from '../utils/currency'
import { formatIsoDate } from '../utils/date'

export default {
  name: 'Orders',
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName, translateCustomerName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const orders = ref([])
    const restockingOrders = ref([])
    const restockingLoading = ref(true)
    const restockingError = ref(false)

    // Use shared filters
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters
    } = useFilters()

    const loadOrders = async () => {
      try {
        loading.value = true
        const filters = getCurrentFilters()
        const fetchedOrders = await api.getOrders(filters)

        // Sort orders by order_date (earliest first)
        orders.value = fetchedOrders.sort((a, b) => {
          const dateA = new Date(a.order_date)
          const dateB = new Date(b.order_date)
          return dateA - dateB
        })
      } catch (err) {
        error.value = 'Failed to load orders: ' + err.message
      } finally {
        loading.value = false
      }
    }

    // Restocking orders carry no warehouse/category/status/month fields, so the
    // shared filters don't apply: they are loaded once on mount, not on filter change.
    // The server already returns them newest first, so no client-side sort.
    const loadRestockingOrders = async () => {
      try {
        restockingLoading.value = true
        restockingError.value = false
        restockingOrders.value = await api.getRestockingOrders()
      } catch (err) {
        restockingError.value = true
        console.error('Failed to load restocking orders:', err)
      } finally {
        restockingLoading.value = false
      }
    }

    // Watch for filter changes and reload data
    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], () => {
      loadOrders()
    })

    const getOrdersByStatus = (status) => {
      return orders.value.filter(order => order.status === status)
    }

    const getOrderStatusClass = (status) => {
      const statusMap = {
        'Delivered': 'success',
        'Shipped': 'info',
        'Processing': 'warning',
        'Backordered': 'danger'
      }
      return statusMap[status] || 'info'
    }

    const formatDate = (dateString) => {
      const { currentLocale } = useI18n()
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return new Date(dateString).toLocaleDateString(locale, {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    onMounted(() => {
      loadOrders()
      loadRestockingOrders()
    })

    return {
      t,
      loading,
      error,
      orders,
      restockingOrders,
      restockingLoading,
      restockingError,
      currentLocale,
      currentCurrency,
      formatCurrencyWithDecimals,
      formatIsoDate,
      getOrdersByStatus,
      getOrderStatusClass,
      formatDate,
      translateProductName,
      translateCustomerName
    }
  }
}
</script>

<style scoped>
/* Fixed table layout to prevent column shifting */
.orders-table {
  table-layout: fixed;
  min-width: 920px;
}

.col-order-number { width: 130px; }
.col-customer { width: 180px; }
.col-items { width: 170px; }
.col-status { width: 130px; }
.col-date { width: 130px; }
.col-value { width: 120px; }

th.num,
td.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.card-title {
  margin: 0;
}

.col-items {
  width: 200px;
}

.col-status {
  width: 130px;
}

.col-date {
  width: 140px;
}

.col-value {
  width: 120px;
}

/* Submitted restocking orders: wide enough to stay legible, scrolls inside .table-container on narrow screens */
.submitted-table {
  min-width: 680px;
}

.submitted-table .num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.submitted-empty {
  padding: var(--space-6) var(--space-4);
  text-align: center;
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

/* Items details styling */
.items-details {
  position: relative;
}

.items-summary {
  cursor: pointer;
  color: var(--color-accent-strong);
  font-weight: var(--weight-medium);
  list-style: none;
  user-select: none;
  display: inline-block;
  border-radius: var(--radius-sm);
}

.items-summary::-webkit-details-marker {
  display: none;
}

.items-summary::before {
  content: '\25B6';
  display: inline-block;
  margin-right: 6px;
  font-size: var(--text-xs);
  transition: transform 0.2s;
}

.items-details[open] .items-summary::before {
  transform: rotate(90deg);
}

.items-summary:hover {
  text-decoration: underline;
}

.items-summary:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

.items-dropdown {
  position: absolute;
  top: 100%;
  left: 0;
  margin-top: var(--space-2);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
  padding: var(--space-3);
  z-index: 10;
  min-width: 280px;
  max-width: 400px;
}

.item-entry {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-2);
  border-bottom: 1px solid var(--color-border);
}

.item-entry:last-child {
  border-bottom: none;
}

.item-name {
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  color: var(--color-text);
}

.item-meta {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

.empty-state {
  padding: var(--space-8) var(--space-4);
  text-align: center;
  color: var(--color-text-muted);
}
</style>
