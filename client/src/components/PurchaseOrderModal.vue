<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" role="dialog" aria-modal="true" @click.stop>
          <div class="modal-header">
            <div class="header-text">
              <h3 class="modal-title">
                {{ mode === 'view' ? t('purchaseOrder.viewTitle') : t('purchaseOrder.createTitle') }}
              </h3>
              <div class="header-meta">
                <strong>{{ translateProductName(backlogItem.item_name) }}</strong>
                <span class="mono">{{ backlogItem.item_sku }}</span>
                <span>{{ t('purchaseOrder.order') }} <span class="mono">{{ backlogItem.order_id }}</span></span>
              </div>
            </div>
            <button class="close-button" :aria-label="t('common.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <!-- View mode -->
          <div v-if="mode === 'view'" class="modal-body">
            <div v-if="viewLoading" class="state-message">{{ t('common.loading') }}</div>
            <div v-else-if="viewError" class="error-banner">{{ viewError }}</div>
            <div v-else-if="existingPO" class="info-grid">
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.poNumber') }}</div>
                <div class="info-value mono">{{ existingPO.po_number }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.status') }}</div>
                <div class="info-value">
                  <span class="status-badge" :class="existingPO.status.toLowerCase()">{{ existingPO.status }}</span>
                </div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.supplier') }}</div>
                <div class="info-value">{{ existingPO.supplier_name }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.quantity') }}</div>
                <div class="info-value">{{ existingPO.quantity }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.unitCost') }}</div>
                <div class="info-value">{{ formatMoney(existingPO.unit_cost) }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.total') }}</div>
                <div class="info-value">{{ formatMoney(existingPO.total_cost) }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.expectedDelivery') }}</div>
                <div class="info-value">{{ formatDate(existingPO.expected_delivery_date) }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t('purchaseOrder.createdDate') }}</div>
                <div class="info-value">{{ formatDate(existingPO.created_date) }}</div>
              </div>
              <div class="info-item full">
                <div class="info-label">{{ t('purchaseOrder.notes') }}</div>
                <div class="info-value notes">{{ existingPO.notes || t('purchaseOrder.noNotes') }}</div>
              </div>
            </div>
          </div>

          <!-- Create mode -->
          <form v-else class="po-form" novalidate @submit.prevent="submit">
            <div class="modal-body">
              <div class="shortage-note">
                {{ t('purchaseOrder.shortage') }}: <strong>{{ shortage }}</strong>
                {{ t('dashboard.inventoryShortages.unitsShort') }}
              </div>

              <div v-if="submitError" class="error-banner" role="alert">{{ submitError }}</div>

              <div class="form-grid">
                <div class="form-field full">
                  <label for="po-supplier">{{ t('purchaseOrder.supplier') }}</label>
                  <input id="po-supplier" v-model="form.supplier_name" type="text" maxlength="200" autocomplete="off" />
                  <div v-if="touched.supplier_name && errors.supplier_name" class="field-error">{{ errors.supplier_name }}</div>
                </div>

                <div class="form-field">
                  <label for="po-quantity">{{ t('purchaseOrder.quantity') }}</label>
                  <input id="po-quantity" v-model.number="form.quantity" type="number" min="1" step="1" />
                  <div v-if="touched.quantity && errors.quantity" class="field-error">{{ errors.quantity }}</div>
                </div>

                <div class="form-field">
                  <label for="po-unit-cost">{{ t('purchaseOrder.unitCost') }}</label>
                  <input id="po-unit-cost" v-model.number="form.unit_cost" type="number" min="0" step="0.01" />
                  <div v-if="touched.unit_cost && errors.unit_cost" class="field-error">{{ errors.unit_cost }}</div>
                </div>

                <div class="form-field">
                  <label for="po-date">{{ t('purchaseOrder.expectedDelivery') }}</label>
                  <input id="po-date" v-model="form.expected_delivery_date" type="date" :min="todayString" />
                  <div v-if="touched.expected_delivery_date && errors.expected_delivery_date" class="field-error">{{ errors.expected_delivery_date }}</div>
                </div>

                <div class="form-field total-field">
                  <label>{{ t('purchaseOrder.total') }}</label>
                  <div class="total-value" data-testid="po-total">{{ formatMoney(total) }}</div>
                </div>

                <div class="form-field full">
                  <label for="po-notes">{{ t('purchaseOrder.notes') }}</label>
                  <textarea id="po-notes" v-model="form.notes" rows="3" maxlength="1000"></textarea>
                  <div v-if="touched.notes && errors.notes" class="field-error">{{ errors.notes }}</div>
                </div>
              </div>
            </div>

            <div class="modal-footer">
              <button type="button" class="btn-secondary" @click="close">{{ t('common.cancel') }}</button>
              <button type="submit" class="btn-primary" :disabled="!isValid || submitting">
                {{ submitting ? t('purchaseOrder.submitting') : t('purchaseOrder.submit') }}
              </button>
            </div>
          </form>

          <div v-if="mode === 'view'" class="modal-footer">
            <button type="button" class="btn-secondary" @click="close">{{ t('common.close') }}</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  mode: { type: String, default: 'create', validator: (v) => ['create', 'view'].includes(v) }
})

const emit = defineEmits(['close', 'po-created'])

const { t, currentCurrency, translateProductName } = useI18n()

const DEFAULT_LEAD_DAYS = 7

const form = reactive({
  supplier_name: '',
  quantity: 1,
  unit_cost: '',
  expected_delivery_date: '',
  notes: ''
})
const touched = reactive({})
const submitting = ref(false)
const submitError = ref(null)

const existingPO = ref(null)
const viewLoading = ref(false)
const viewError = ref(null)

// Dates are built from local parts: toISOString() is UTC and shifts the day
// for users west/east of UTC late/early in the day, which would make "today"
// look like a past date to the backend.
const toDateString = (date) => {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

const dateFromToday = (days) => {
  const d = new Date()
  d.setDate(d.getDate() + days)
  return toDateString(d)
}

// Recomputed on open so a modal left mounted across midnight does not keep a stale "today".
const todayString = ref(toDateString(new Date()))

const shortage = computed(() => {
  if (!props.backlogItem) return 0
  return Math.max(props.backlogItem.quantity_needed - props.backlogItem.quantity_available, 0)
})

const total = computed(() => {
  const q = Number(form.quantity)
  const c = Number(form.unit_cost)
  if (!Number.isFinite(q) || !Number.isFinite(c) || form.unit_cost === '') return 0
  return q * c
})

// Mirrors the backend validation so Submit is only enabled for payloads it will accept.
const errors = computed(() => {
  const e = {}
  const supplier = (form.supplier_name || '').trim()
  if (!supplier) e.supplier_name = t('purchaseOrder.errors.supplierRequired')
  else if (supplier.length > 200) e.supplier_name = t('purchaseOrder.errors.supplierTooLong')

  if (!Number.isInteger(form.quantity) || form.quantity <= 0) e.quantity = t('purchaseOrder.errors.quantityInvalid')

  if (typeof form.unit_cost !== 'number' || !Number.isFinite(form.unit_cost) || form.unit_cost <= 0) {
    e.unit_cost = t('purchaseOrder.errors.unitCostInvalid')
  }

  if (!form.expected_delivery_date) e.expected_delivery_date = t('purchaseOrder.errors.dateRequired')
  // YYYY-MM-DD strings compare correctly lexicographically.
  else if (form.expected_delivery_date < todayString.value) e.expected_delivery_date = t('purchaseOrder.errors.datePast')

  if ((form.notes || '').length > 1000) e.notes = t('purchaseOrder.errors.notesTooLong')
  return e
})

const isValid = computed(() => Object.keys(errors.value).length === 0)

const resetForm = () => {
  const item = props.backlogItem
  todayString.value = toDateString(new Date())
  form.supplier_name = ''
  form.quantity = shortage.value > 0 ? shortage.value : 1
  form.unit_cost = item && item.suggested_unit_cost != null ? item.suggested_unit_cost : ''
  form.expected_delivery_date = dateFromToday(
    item && item.lead_time_days != null ? item.lead_time_days : DEFAULT_LEAD_DAYS
  )
  form.notes = ''
  Object.keys(touched).forEach((k) => delete touched[k])
  submitError.value = null
  submitting.value = false
}

// Guards against out-of-order responses when the modal is reopened for another item mid-request.
let viewRequestId = 0

const loadPO = async () => {
  const requestId = ++viewRequestId
  existingPO.value = null
  viewError.value = null
  viewLoading.value = true
  try {
    const po = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
    if (requestId !== viewRequestId) return
    existingPO.value = po
  } catch (err) {
    if (requestId !== viewRequestId) return
    viewError.value = err.response?.status === 404
      ? t('purchaseOrder.notFound')
      : t('purchaseOrder.loadFailed')
    console.error('Failed to load purchase order:', err)
  } finally {
    if (requestId === viewRequestId) viewLoading.value = false
  }
}

watch(
  () => [props.isOpen, props.backlogItem, props.mode],
  ([open, item, mode]) => {
    if (!open || !item) return
    if (mode === 'view') loadPO()
    else resetForm()
  },
  { immediate: true }
)

// Errors are only shown once a field is edited, so a fresh form is not covered in red.
watch(
  () => [form.supplier_name, form.quantity, form.unit_cost, form.expected_delivery_date, form.notes],
  (vals, old) => {
    const keys = ['supplier_name', 'quantity', 'unit_cost', 'expected_delivery_date', 'notes']
    keys.forEach((k, i) => {
      if (vals[i] !== old[i]) touched[k] = true
    })
  },
  // sync so programmatic writes in resetForm() fire before touched is cleared there;
  // a default-flush watcher would run afterwards and mark every field touched on open.
  { flush: 'sync' }
)

const extractDetail = (err) => {
  const detail = err.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    // 422 detail is a list of pydantic errors
    return detail.map((d) => d.msg).filter(Boolean).join('; ')
  }
  return null
}

const submit = async () => {
  // Guard against double submit (Enter key + click, slow network).
  if (submitting.value || !isValid.value) return
  submitting.value = true
  submitError.value = null
  try {
    const po = await api.createPurchaseOrder({
      backlog_item_id: props.backlogItem.id,
      supplier_name: form.supplier_name.trim(),
      quantity: form.quantity,
      unit_cost: form.unit_cost,
      expected_delivery_date: form.expected_delivery_date,
      notes: form.notes.trim() || null
    })
    emit('po-created', po)
  } catch (err) {
    if (err.response?.status === 409) {
      submitError.value = t('purchaseOrder.alreadyExists')
    } else {
      submitError.value = extractDetail(err) || t('purchaseOrder.createFailed')
    }
    console.error('Failed to create purchase order:', err)
  } finally {
    submitting.value = false
  }
}

const close = () => emit('close')

const onKeydown = (e) => {
  if (e.key === 'Escape' && props.isOpen) close()
}
onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))

const formatMoney = (amount) => formatCurrencyWithDecimals(Number(amount) || 0, currentCurrency.value, 2)

const formatDate = (value) => {
  if (!value) return 'N/A'
  // Bare YYYY-MM-DD parses as UTC; anchor to local noon so the displayed day does not shift.
  const date = new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T12:00:00` : value)
  if (isNaN(date.getTime())) return value
  return date.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 1rem;
}

.modal-container {
  background: white;
  border-radius: 12px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
  max-width: 640px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.po-form {
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
}

.modal-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
  margin: 0 0 0.5rem 0;
}

.header-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1rem;
  font-size: 0.875rem;
  color: #64748b;
}

.header-meta strong {
  color: #0f172a;
}

.mono {
  font-family: 'Monaco', 'Courier New', monospace;
}

.close-button {
  background: none;
  border: none;
  color: #64748b;
  cursor: pointer;
  padding: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  transition: all 0.15s ease;
}

.close-button:hover {
  background: #f1f5f9;
  color: #0f172a;
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem;
}

.shortage-note {
  font-size: 0.875rem;
  color: #64748b;
  margin-bottom: 1rem;
}

.shortage-note strong {
  color: #dc2626;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1rem;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
  min-width: 0;
}

.form-field.full,
.info-item.full {
  grid-column: 1 / -1;
}

.form-field label,
.info-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.form-field input,
.form-field textarea {
  padding: 0.625rem 0.75rem;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 0.875rem;
  font-family: inherit;
  color: #0f172a;
  background: white;
  resize: vertical;
}

.form-field input:focus,
.form-field textarea:focus {
  outline: none;
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15);
}

.field-error {
  font-size: 0.75rem;
  color: #dc2626;
}

.total-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
  padding: 0.25rem 0;
}

.error-banner {
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  color: #991b1b;
  font-size: 0.875rem;
}

.state-message {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.25rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.info-value {
  font-size: 0.938rem;
  color: #0f172a;
  font-weight: 500;
}

.info-value.notes {
  white-space: pre-wrap;
  font-weight: 400;
}

.status-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: 6px;
  font-size: 0.813rem;
  font-weight: 600;
  background: #dbeafe;
  color: #1e40af;
}

.modal-footer {
  padding: 1.25rem 1.5rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-secondary,
.btn-primary {
  padding: 0.625rem 1.25rem;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary {
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  color: #334155;
}

.btn-secondary:hover {
  background: #e2e8f0;
  border-color: #cbd5e1;
}

.btn-primary {
  background: #0f172a;
  border: 1px solid #0f172a;
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: #1e293b;
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

@media (max-width: 520px) {
  .form-grid,
  .info-grid {
    grid-template-columns: 1fr;
  }
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}
</style>
