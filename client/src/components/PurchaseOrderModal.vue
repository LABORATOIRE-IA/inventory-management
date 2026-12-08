<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" role="dialog" aria-modal="true" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">{{ mode === 'view' ? 'Purchase Order' : 'Create Purchase Order' }}</h3>
            <button class="close-button" aria-label="Close" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-summary">
              <div class="item-name">{{ translateProductName(backlogItem.item_name) }}</div>
              <div class="item-meta">
                SKU {{ backlogItem.item_sku }} &middot; Order {{ backlogItem.order_id }} &middot;
                Shortage {{ shortage }} units
              </div>
            </div>

            <!-- Create mode -->
            <form v-if="mode !== 'view'" id="po-form" class="po-form" novalidate @submit.prevent="submit">
              <div v-if="submitError" class="form-error" role="alert">{{ submitError }}</div>

              <div class="field">
                <label for="po-supplier">Supplier name</label>
                <input id="po-supplier" v-model="form.supplier_name" type="text" maxlength="200" />
                <div v-if="errors.supplier_name" class="field-error">{{ errors.supplier_name }}</div>
              </div>

              <div class="field-row">
                <div class="field">
                  <label for="po-quantity">Quantity</label>
                  <input id="po-quantity" v-model.number="form.quantity" type="number" min="1" step="1" />
                  <div v-if="errors.quantity" class="field-error">{{ errors.quantity }}</div>
                </div>
                <div class="field">
                  <label for="po-unit-cost">Unit cost (USD)</label>
                  <input id="po-unit-cost" v-model.number="form.unit_cost" type="number" min="0" step="0.01" />
                  <div v-if="errors.unit_cost" class="field-error">{{ errors.unit_cost }}</div>
                </div>
              </div>

              <div class="field">
                <label for="po-date">Expected delivery date</label>
                <input id="po-date" v-model="form.expected_delivery_date" type="date" />
                <div v-if="errors.expected_delivery_date" class="field-error">{{ errors.expected_delivery_date }}</div>
              </div>

              <div class="field">
                <label for="po-notes">Notes (optional)</label>
                <textarea id="po-notes" v-model="form.notes" rows="3" maxlength="1000"></textarea>
              </div>

              <div class="total-row">
                <span>Total</span>
                <strong data-testid="po-total">{{ formatMoney(formTotal) }}</strong>
              </div>
            </form>

            <!-- View mode -->
            <template v-else>
              <div v-if="loading" class="state-message">Loading purchase order...</div>
              <div v-else-if="loadError" class="form-error" role="alert">{{ loadError }}</div>
              <div v-else-if="purchaseOrder" class="info-grid">
                <div class="info-item">
                  <div class="info-label">PO ID</div>
                  <div class="info-value mono">{{ purchaseOrder.id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Status</div>
                  <div class="info-value"><span class="badge info">{{ purchaseOrder.status }}</span></div>
                </div>
                <div class="info-item">
                  <div class="info-label">Supplier</div>
                  <div class="info-value">{{ purchaseOrder.supplier_name }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Quantity</div>
                  <div class="info-value">{{ purchaseOrder.quantity }} units</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Unit cost</div>
                  <div class="info-value">{{ formatMoney(purchaseOrder.unit_cost) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Total</div>
                  <div class="info-value">{{ formatMoney(purchaseOrder.quantity * purchaseOrder.unit_cost) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Expected delivery</div>
                  <div class="info-value">{{ formatDate(purchaseOrder.expected_delivery_date) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Created</div>
                  <div class="info-value">{{ formatDate(purchaseOrder.created_date) }}</div>
                </div>
                <div class="info-item full">
                  <div class="info-label">Notes</div>
                  <div class="info-value">{{ purchaseOrder.notes || 'None' }}</div>
                </div>
              </div>
            </template>
          </div>

          <div class="modal-footer">
            <button type="button" class="btn-secondary" @click="close">
              {{ mode === 'view' ? 'Close' : 'Cancel' }}
            </button>
            <button
              v-if="mode !== 'view'"
              type="submit"
              form="po-form"
              class="btn-primary"
              :disabled="saving"
            >
              {{ saving ? 'Saving...' : 'Create PO' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  mode: { type: String, default: 'create' }
})

const emit = defineEmits(['close', 'po-created'])

const { currentCurrency, translateProductName } = useI18n()

const form = reactive({
  supplier_name: '',
  quantity: 1,
  unit_cost: 0,
  expected_delivery_date: '',
  notes: ''
})
const errors = reactive({})
const submitError = ref('')
const saving = ref(false)

const purchaseOrder = ref(null)
const loading = ref(false)
const loadError = ref('')

const shortage = computed(() => {
  if (!props.backlogItem) return 0
  return Math.max(props.backlogItem.quantity_needed - props.backlogItem.quantity_available, 0)
})

const formTotal = computed(() => {
  const q = Number(form.quantity)
  const c = Number(form.unit_cost)
  return Number.isFinite(q) && Number.isFinite(c) ? q * c : 0
})

const formatMoney = (amount) => formatCurrencyWithDecimals(amount || 0, currentCurrency.value, 2)

const formatDate = (value) => {
  if (!value) return 'N/A'
  // Bare YYYY-MM-DD strings parse as UTC; pin to UTC so the displayed day doesn't shift by timezone.
  const date = new Date(value)
  if (isNaN(date.getTime())) return 'N/A'
  return date.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' })
}

const resetForm = () => {
  form.supplier_name = ''
  form.quantity = shortage.value || 1
  form.unit_cost = 0
  form.expected_delivery_date = ''
  form.notes = ''
  Object.keys(errors).forEach(k => delete errors[k])
  submitError.value = ''
  saving.value = false
}

const loadPO = async () => {
  loading.value = true
  loadError.value = ''
  purchaseOrder.value = null
  const requestedId = props.backlogItem.id
  try {
    const po = await api.getPurchaseOrderByBacklogItem(requestedId)
    // Ignore stale responses if the modal moved to another item meanwhile.
    if (props.backlogItem?.id === requestedId) purchaseOrder.value = po
  } catch (err) {
    console.error('Failed to load purchase order:', err)
    loadError.value = err.response?.status === 404
      ? 'No purchase order exists for this item.'
      : 'Failed to load purchase order.'
  } finally {
    loading.value = false
  }
}

watch(
  () => [props.isOpen, props.backlogItem?.id, props.mode],
  ([open]) => {
    if (!open || !props.backlogItem) return
    if (props.mode === 'view') loadPO()
    else resetForm()
  },
  { immediate: true }
)

const validate = () => {
  Object.keys(errors).forEach(k => delete errors[k])
  if (!form.supplier_name.trim()) errors.supplier_name = 'Supplier name is required.'
  if (!Number.isInteger(form.quantity) || form.quantity <= 0) errors.quantity = 'Quantity must be a whole number greater than 0.'
  if (typeof form.unit_cost !== 'number' || !Number.isFinite(form.unit_cost) || form.unit_cost < 0) errors.unit_cost = 'Unit cost must be 0 or more.'
  if (!form.expected_delivery_date) errors.expected_delivery_date = 'Expected delivery date is required.'
  return Object.keys(errors).length === 0
}

const extractDetail = (err) => {
  const detail = err.response?.data?.detail
  if (Array.isArray(detail)) {
    return detail.map(d => `${(d.loc || []).slice(1).join('.') || 'field'}: ${d.msg}`).join('; ')
  }
  return typeof detail === 'string' ? detail : ''
}

const submit = async () => {
  if (saving.value) return
  submitError.value = ''
  if (!validate()) return

  saving.value = true
  try {
    const po = await api.createPurchaseOrder({
      backlog_item_id: props.backlogItem.id,
      supplier_name: form.supplier_name.trim(),
      quantity: form.quantity,
      unit_cost: form.unit_cost,
      expected_delivery_date: form.expected_delivery_date, // date input already yields YYYY-MM-DD
      notes: form.notes.trim() || null
    })
    emit('po-created', po)
  } catch (err) {
    const status = err.response?.status
    const detail = extractDetail(err)
    if (status === 409) submitError.value = detail || 'A purchase order already exists for this item.'
    else if (status === 422) submitError.value = detail || 'The purchase order details are invalid.'
    else if (status === 404) submitError.value = detail || 'This backlog item no longer exists.'
    else submitError.value = 'Failed to create purchase order. Please try again.'
    console.error('Create PO failed:', err)
  } finally {
    saving.value = false
  }
}

const close = () => emit('close')
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(12, 17, 19, 0.55);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: var(--space-4);
}

.modal-container {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  max-width: 560px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-4) var(--space-6);
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  font-size: var(--text-base);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

.close-button {
  background: none;
  border: none;
  color: var(--color-text-muted);
  cursor: pointer;
  padding: var(--space-2);
  display: flex;
  border-radius: var(--radius-sm);
  transition: background-color 0.15s ease, color 0.15s ease;
}

.close-button:hover { background: var(--color-surface-muted); color: var(--color-text); }
.close-button:focus-visible,
.btn-secondary:focus-visible,
.btn-primary:focus-visible { outline: none; box-shadow: var(--focus-ring); }

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-6);
}

.item-summary {
  padding-bottom: var(--space-4);
  margin-bottom: var(--space-5);
  border-bottom: 1px solid var(--color-border);
}

.item-name {
  font-size: var(--text-base);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

.item-meta {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  margin-top: var(--space-1);
}

.po-form { display: flex; flex-direction: column; gap: var(--space-4); }
.field { display: flex; flex-direction: column; gap: var(--space-1); flex: 1; min-width: 0; }
.field-row { display: flex; gap: var(--space-4); }

.field label {
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  color: var(--color-text-muted);
}

.field input,
.field textarea {
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  font-size: var(--text-sm);
  font-family: inherit;
  color: var(--color-text);
  background: var(--color-surface);
}

.field input:focus,
.field textarea:focus {
  outline: none;
  border-color: var(--color-accent);
  box-shadow: var(--focus-ring);
}

.field textarea { resize: vertical; }

.field-error { font-size: var(--text-xs); color: var(--color-danger-text); }

.form-error {
  padding: var(--space-3) var(--space-4);
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
  border-radius: var(--radius-sm);
  font-size: var(--text-sm);
}

.state-message { color: var(--color-text-muted); font-size: var(--text-sm); }

.total-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--space-3) var(--space-4);
  background: var(--color-bg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  color: var(--color-text-body);
}

.total-row strong { font-size: var(--text-base); color: var(--color-text); }

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-5);
}

.info-item { display: flex; flex-direction: column; gap: var(--space-1); min-width: 0; }
.info-item.full { grid-column: 1 / -1; }
.info-label { font-size: var(--text-xs); font-weight: var(--weight-medium); color: var(--color-text-muted); }
.info-value { font-size: var(--text-sm); font-weight: var(--weight-medium); color: var(--color-text); overflow-wrap: anywhere; }
.info-value.mono {
  font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace;
  color: var(--color-accent-strong);
}

.modal-footer {
  padding: var(--space-4) var(--space-6);
  border-top: 1px solid var(--color-border);
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
}

.btn-secondary,
.btn-primary {
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-sm);
  font-weight: var(--weight-medium);
  font-size: var(--text-sm);
  cursor: pointer;
  font-family: inherit;
  transition: background-color 0.15s ease;
}

.btn-secondary {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  color: var(--color-text-body);
}
.btn-secondary:hover { background: var(--color-surface-muted); }

.btn-primary {
  background: var(--color-accent-strong);
  border: 1px solid var(--color-accent-strong);
  color: #fff;
}
.btn-primary:hover:not(:disabled) { background: #006a96; }
.btn-primary:disabled { opacity: 0.6; cursor: not-allowed; }

.modal-enter-active,
.modal-leave-active { transition: opacity 0.2s ease; }
.modal-enter-from,
.modal-leave-to { opacity: 0; }
.modal-enter-active .modal-container,
.modal-leave-active .modal-container { transition: transform 0.2s ease; }
.modal-enter-from .modal-container,
.modal-leave-to .modal-container { transform: scale(0.95); }
</style>
