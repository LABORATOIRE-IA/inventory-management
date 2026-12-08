<script setup>
import { computed } from 'vue'
import { useI18n } from '../../composables/useI18n'

const props = defineProps({
  // Desktop: icons-only mode. Ignored visually when rendered as a mobile drawer.
  collapsed: { type: Boolean, default: false },
  // Rail mode only: expanded panel floats over content instead of taking layout space
  floating: { type: Boolean, default: false },
  // Rendered as an off-canvas drawer (< 768px)
  drawer: { type: Boolean, default: false },
  drawerOpen: { type: Boolean, default: false }
})
const emit = defineEmits(['toggle-collapse', 'close'])

const { t } = useI18n()

// In drawer mode the sidebar is always full width, so "collapsed" only applies on desktop.
const iconsOnly = computed(() => props.collapsed && !props.drawer)

// Inline lucide-style icons: each entry is a list of SVG path `d` strings.
const groups = computed(() => [
  {
    key: 'main',
    items: [
      { to: '/', label: t('nav.overview'), paths: ['M3 9.5 12 3l9 6.5V20a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z', 'M9 21v-7h6v7'] },
      { to: '/inventory', label: t('nav.inventory'), paths: ['M21 8 12 3 3 8v8l9 5 9-5z', 'M3 8l9 5 9-5', 'M12 13v8'] },
      { to: '/orders', label: t('nav.orders'), paths: ['M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z', 'M3 6h18', 'M16 10a4 4 0 0 1-8 0'] }
    ]
  },
  {
    key: 'insights',
    items: [
      { to: '/spending', label: t('nav.finance'), paths: ['M12 2v20', 'M17 6H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6'] },
      { to: '/demand', label: t('nav.demandForecast'), paths: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6'] },
      // refresh-cw: restocking is a recurring replenishment cycle
      { to: '/restocking', label: t('nav.restocking'), paths: ['M3 12a9 9 0 0 1 15-6.7L21 8', 'M21 3v5h-5', 'M21 12a9 9 0 0 1-15 6.7L3 16', 'M8 16H3v5'] },
      { to: '/reports', label: t('nav.reports'), paths: ['M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z', 'M14 2v6h6', 'M8 13h8', 'M8 17h5'] }
    ]
  }
])
</script>

<template>
  <aside
    class="sidebar"
    :class="{ 'is-collapsed': iconsOnly, 'is-floating': floating, 'is-drawer': drawer, 'is-open': drawerOpen }"
    :aria-hidden="drawer && !drawerOpen ? 'true' : undefined"
    :inert="drawer && !drawerOpen ? true : undefined"
  >
    <div class="brand">
      <span class="monogram" aria-hidden="true">{{ t('nav.companyName').charAt(0) }}</span>
      <div v-if="!iconsOnly" class="brand-text">
        <span class="brand-name">{{ t('nav.companyName') }}</span>
        <span class="brand-sub">{{ t('nav.subtitle') }}</span>
      </div>
      <button
        v-if="drawer"
        type="button"
        class="icon-btn close-btn"
        :aria-label="t('nav.closeMenu')"
        @click="emit('close')"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12" /></svg>
      </button>
    </div>

    <nav :aria-label="t('nav.mainNavigation')" class="nav">
      <ul v-for="group in groups" :key="group.key" class="nav-group">
        <li v-for="item in group.items" :key="item.to">
          <!-- router-link adds aria-current="page" via exact-active class handling -->
          <router-link
            :to="item.to"
            class="nav-link"
            :title="iconsOnly ? item.label : undefined"
            :aria-label="iconsOnly ? item.label : undefined"
          >
            <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
              <path v-for="d in item.paths" :key="d" :d="d" />
            </svg>
            <span v-if="!iconsOnly" class="nav-label">{{ item.label }}</span>
          </router-link>
        </li>
      </ul>
    </nav>

    <button
      v-if="!drawer"
      type="button"
      class="collapse-btn"
      :aria-label="iconsOnly ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
      :aria-expanded="!iconsOnly"
      :title="iconsOnly ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
      @click="emit('toggle-collapse')"
    >
      <svg class="nav-icon chevron" :class="{ flipped: iconsOnly }" viewBox="0 0 24 24" aria-hidden="true">
        <path d="m11 17-5-5 5-5M18 17l-5-5 5-5" />
      </svg>
      <span v-if="!iconsOnly" class="nav-label">{{ t('nav.collapseSidebar') }}</span>
    </button>
  </aside>
</template>

<style scoped>
.sidebar {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--color-sidebar-bg);
  color: var(--color-sidebar-text);
  padding: var(--space-3);
  gap: var(--space-4);
  overflow: hidden;
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 44px;
  padding: 0 var(--space-2);
  min-width: 0;
}

.sidebar.is-collapsed .brand {
  padding: 0;
  justify-content: center;
}

.monogram {
  flex: none;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  background: var(--color-accent);
  color: var(--color-sidebar-bg);
  font-weight: var(--weight-semibold);
  font-size: var(--text-base);
  display: grid;
  place-items: center;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}

.brand-name {
  color: var(--color-sidebar-text-strong);
  font-size: var(--text-sm);
  font-weight: var(--weight-semibold);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-sub {
  font-size: var(--text-xs);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.nav {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.nav-group {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

/* Second group is separated by a hairline divider */
.nav-group + .nav-group {
  border-top: 1px solid var(--color-sidebar-border);
  padding-top: var(--space-4);
}

.nav-link,
.collapse-btn {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-sidebar-text);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  text-decoration: none;
  cursor: pointer;
  width: 100%;
  white-space: nowrap;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.sidebar.is-collapsed .nav-link,
.sidebar.is-collapsed .collapse-btn {
  justify-content: center;
  padding: 0;
}

.nav-link:hover,
.collapse-btn:hover {
  background: var(--color-sidebar-hover);
  color: var(--color-sidebar-text-strong);
}

.nav-link:focus-visible,
.collapse-btn:focus-visible,
.icon-btn:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

/* Active: tinted background + left accent bar */
.nav-link.router-link-exact-active {
  background: var(--color-sidebar-active-bg);
  color: var(--color-sidebar-text-strong);
}

.nav-link.router-link-exact-active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--color-accent);
}

.nav-link.router-link-exact-active .nav-icon {
  color: var(--color-accent);
}

.nav-icon {
  flex: none;
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.chevron { transition: transform 0.2s ease; }
.chevron.flipped { transform: rotate(180deg); }

.collapse-btn {
  border-top: 1px solid var(--color-sidebar-border);
  border-radius: var(--radius-sm);
  margin-top: auto;
}

.icon-btn {
  flex: none;
  width: 32px;
  height: 32px;
  display: grid;
  place-items: center;
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-sidebar-text);
  cursor: pointer;
}

.icon-btn:hover { background: var(--color-sidebar-hover); color: var(--color-sidebar-text-strong); }

.icon-btn svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
}

/* Rail overlay: the slot stays 72px wide; the expanded panel overlays content */
.sidebar.is-floating {
  position: absolute;
  top: 0;
  left: 0;
  width: var(--sidebar-width);
  box-shadow: var(--shadow-md);
}

/* Drawer mode: fixed off-canvas panel, slides in when open */
.sidebar.is-drawer {
  position: fixed;
  inset: 0 auto 0 0;
  width: min(var(--sidebar-width), 85vw);
  z-index: 300;
  transform: translateX(-100%);
  transition: transform 0.25s ease, visibility 0.25s;
  visibility: hidden;
}

.sidebar.is-drawer.is-open {
  transform: translateX(0);
  visibility: visible;
  box-shadow: var(--shadow-md);
}

@media (prefers-reduced-motion: reduce) {
  .sidebar.is-drawer, .nav-link, .chevron { transition: none; }
}
</style>
