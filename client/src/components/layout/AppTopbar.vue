<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from '../../composables/useI18n'
import FilterBar from '../FilterBar.vue'
import LanguageSwitcher from '../LanguageSwitcher.vue'
import ProfileMenu from '../ProfileMenu.vue'

defineProps({
  // Show the hamburger (only when the sidebar is an off-canvas drawer)
  showMenuButton: { type: Boolean, default: false },
  drawerOpen: { type: Boolean, default: false }
})
const emit = defineEmits(['open-menu', 'show-profile-details', 'show-tasks'])

const { t } = useI18n()
const route = useRoute()

// Route path -> existing nav i18n key. Unknown paths fall back to the company name.
// Using a computed keeps the title reactive to both route and locale changes.
const titleKeys = {
  '/': 'nav.overview',
  '/inventory': 'nav.inventory',
  '/orders': 'nav.orders',
  '/spending': 'nav.finance',
  '/demand': 'nav.demandForecast',
  '/restocking': 'nav.restocking',
  '/reports': 'nav.reports'
}
const pageTitle = computed(() => t(titleKeys[route.path] || 'nav.companyName'))
</script>

<template>
  <header class="topbar">
    <button
      v-if="showMenuButton"
      type="button"
      class="menu-btn"
      :aria-label="t('nav.openMenu')"
      :aria-expanded="drawerOpen"
      @click="emit('open-menu')"
    >
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" /></svg>
    </button>

    <h1 class="topbar-title">{{ pageTitle }}</h1>

    <div class="topbar-right">
      <!-- Filters can wrap on narrow widths; the bar grows beyond its nominal height then -->
      <FilterBar class="topbar-filters" role="group" :aria-label="t('nav.filters')" />
      <div class="topbar-actions">
        <LanguageSwitcher />
        <ProfileMenu
          @show-profile-details="emit('show-profile-details')"
          @show-tasks="emit('show-tasks')"
        />
      </div>
    </div>
  </header>
</template>

<style scoped>
.topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  min-height: var(--topbar-height);
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-2) var(--space-6);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.topbar-title {
  flex: none;
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  letter-spacing: -0.01em;
  white-space: nowrap;
}

.topbar-right {
  margin-left: auto;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-4);
  min-width: 0;
  flex-wrap: wrap;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.menu-btn {
  flex: none;
  width: 40px;
  height: 40px;
  display: grid;
  place-items: center;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-text);
  cursor: pointer;
}

.menu-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.menu-btn svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
}

@media (max-width: 1023px) {
  .topbar { padding: var(--space-2) var(--space-4); flex-wrap: wrap; }
  .topbar-right { flex: 1 1 100%; margin-left: 0; justify-content: flex-start; }
  .topbar-title { font-size: var(--text-base); }
}
</style>
