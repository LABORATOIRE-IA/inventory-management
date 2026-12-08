<template>
  <div
    class="app-shell"
    :class="{ 'is-collapsed': railLayout, 'is-mobile': isMobile }"
  >
    <!-- Desktop: grid column. Mobile: fixed off-canvas drawer (see AppSidebar). -->
    <div class="sidebar-slot">
      <AppSidebar
        :collapsed="iconsOnly"
        :floating="isRail && overlayOpen"
        :drawer="isMobile"
        :drawer-open="drawerOpen"
        @toggle-collapse="toggleCollapse"
        @close="closeDrawer"
      />
    </div>
    <div v-if="isMobile && drawerOpen" class="drawer-overlay" @click="closeDrawer"></div>

    <div class="main-column">
      <AppTopbar
        :show-menu-button="isMobile"
        :drawer-open="drawerOpen"
        @open-menu="openDrawer"
        @show-profile-details="showProfileDetails = true"
        @show-tasks="showTasks = true"
      />
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, watch, computed } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import AppSidebar from './components/layout/AppSidebar.vue'
import AppTopbar from './components/layout/AppTopbar.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'

export default {
  name: 'App',
  components: {
    AppSidebar,
    AppTopbar,
    ProfileDetailsModal,
    TasksModal
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])
    const route = useRoute()

    // --- Sidebar state ---
    // Desktop collapsed (icons-only) state is persisted so it survives reloads.
    const COLLAPSE_KEY = 'sidebar-collapsed'
    const readCollapsed = () => {
      try { return localStorage.getItem(COLLAPSE_KEY) === 'true' } catch { return false }
    }
    const sidebarCollapsed = ref(readCollapsed())

    // Breakpoints (matchMedia, not resize polling):
    //   < 768px          off-canvas drawer
    //   768px - 1279px   automatic icons-only rail (72px)
    //   >= 1280px        user-controlled collapse, persisted
    const mqlMobile = window.matchMedia('(max-width: 767px)')
    const mqlRail = window.matchMedia('(min-width: 768px) and (max-width: 1279px)')
    const isMobile = ref(mqlMobile.matches)
    const isRail = ref(mqlRail.matches)
    const onMobileChange = (e) => {
      isMobile.value = e.matches
      if (!e.matches) drawerOpen.value = false // leaving mobile: reset drawer
    }
    const onRailChange = (e) => {
      isRail.value = e.matches
      overlayOpen.value = false // a temporary expansion never survives a breakpoint change
    }

    // In rail mode the toggle opens a temporary overlay instead of changing the
    // stored preference, so the automatic mode never overwrites the user's choice.
    const overlayOpen = ref(false)
    const closeOverlay = () => { overlayOpen.value = false }
    const toggleCollapse = () => {
      if (isRail.value) {
        overlayOpen.value = !overlayOpen.value
        return
      }
      sidebarCollapsed.value = !sidebarCollapsed.value
      try { localStorage.setItem(COLLAPSE_KEY, String(sidebarCollapsed.value)) } catch { /* storage unavailable */ }
    }

    // Effective icons-only state: forced in rail mode (unless the overlay is open),
    // otherwise the stored preference.
    const iconsOnly = computed(() => (isRail.value ? !overlayOpen.value : sidebarCollapsed.value))
    // The layout column stays at rail width for the whole rail range, even while the
    // overlay is open, so the expanded panel floats over content without pushing it.
    const railLayout = computed(() => !isMobile.value && (isRail.value || sidebarCollapsed.value))
    const drawerOpen = ref(false)
    const closeDrawer = () => { drawerOpen.value = false }
    const openDrawer = () => { drawerOpen.value = true }

    // Esc closes the drawer or the rail overlay
    const onKeydown = (e) => {
      if (e.key !== 'Escape') return
      if (drawerOpen.value) closeDrawer()
      if (overlayOpen.value) closeOverlay()
    }

    // Click outside the sidebar dismisses the rail overlay. Uses the capture phase on
    // pointerdown so it still fires if a clicked element stops propagation.
    const onPointerDown = (e) => {
      if (overlayOpen.value && !e.target.closest('.sidebar-slot')) closeOverlay()
    }

    // Close the drawer / overlay after navigating
    watch(() => route.fullPath, () => { closeDrawer(); closeOverlay() })

    // Lock page scroll while the drawer is open
    watch(drawerOpen, (open) => {
      document.body.style.overflow = open ? 'hidden' : ''
    })

    onMounted(() => {
      mqlMobile.addEventListener('change', onMobileChange)
      mqlRail.addEventListener('change', onRailChange)
      window.addEventListener('keydown', onKeydown)
      document.addEventListener('pointerdown', onPointerDown, true)
    })
    onBeforeUnmount(() => {
      mqlMobile.removeEventListener('change', onMobileChange)
      mqlRail.removeEventListener('change', onRailChange)
      window.removeEventListener('keydown', onKeydown)
      document.removeEventListener('pointerdown', onPointerDown, true)
      document.body.style.overflow = ''
    })

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      iconsOnly,
      railLayout,
      overlayOpen,
      toggleCollapse,
      isMobile,
      isRail,
      drawerOpen,
      openDrawer,
      closeDrawer,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-family);
  font-size: var(--text-sm);
  background: var(--color-bg);
  color: var(--color-text-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* ---------- App shell ---------- */
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  transition: grid-template-columns 0.2s ease;
}

.app-shell.is-collapsed {
  grid-template-columns: var(--sidebar-width-collapsed) minmax(0, 1fr);
}

.app-shell.is-mobile {
  grid-template-columns: minmax(0, 1fr);
}

.sidebar-slot {
  position: sticky;
  top: 0;
  height: 100vh;
  z-index: 200;
}

/* In drawer mode the slot takes no space; the aside is position: fixed */
.app-shell.is-mobile .sidebar-slot {
  position: static;
  height: 0;
  /* grid items honour z-index even when static; reset so the fixed drawer (z 300) can sit above the overlay (z 250) */
  z-index: auto;
}

.drawer-overlay {
  position: fixed;
  inset: 0;
  background: rgba(12, 17, 19, 0.55);
  z-index: 250;
}

.main-column {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: 1440px;
  margin: 0 auto;
  padding: var(--space-6);
}

@media (max-width: 1023px) {
  .main-content { padding: var(--space-4); }
}

@media (prefers-reduced-motion: reduce) {
  .app-shell { transition: none; }
}

/* ---------- Shared utilities (reused by views) ---------- */
.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-2xl);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.02em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

.card {
  background: var(--color-surface);
  border-radius: var(--radius-md);
  padding: var(--space-5);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-base);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

.kpi-grid,
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-5);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.stat-card:hover {
  border-color: var(--color-text-muted);
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-3xl);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  letter-spacing: -0.02em;
}

.stat-card.warning .stat-value { color: var(--color-warning-text); }
.stat-card.success .stat-value { color: var(--color-success); }
.stat-card.danger .stat-value { color: var(--color-danger-text); }
.stat-card.info .stat-value { color: var(--color-accent-strong); }

/* Tables: 44px rows, sticky header inside .table-container scroll area */
.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead th {
  position: sticky;
  top: 0;
  z-index: 1;
  background: var(--color-surface-muted);
}

th {
  text-align: left;
  height: 40px;
  padding: 0 var(--space-3);
  font-weight: var(--weight-semibold);
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  white-space: nowrap;
}

td {
  height: 44px;
  padding: 0 var(--space-3);
  border-top: 1px solid var(--color-border);
  color: var(--color-text-body);
  font-size: var(--text-sm);
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--color-bg);
}

/* Badges: use .badge.success or .badge--success */
.badge {
  display: inline-flex;
  align-items: center;
  padding: 2px var(--space-3);
  border-radius: 999px;
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.03em;
  line-height: 1.6;
}

.badge.success, .badge--success, .badge.increasing {
  background: var(--color-success-soft);
  color: #00694a;
}

.badge.warning, .badge--warning, .badge.medium {
  background: var(--color-warning-soft);
  color: var(--color-warning-text);
}

.badge.danger, .badge--danger, .badge.decreasing, .badge.high {
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
}

.badge.info, .badge--info, .badge.low {
  background: var(--color-info-soft);
  color: #00587e;
}

.badge.stable {
  background: var(--color-surface-muted);
  color: var(--color-text-body);
}

.loading {
  text-align: center;
  padding: var(--space-8);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

.error {
  background: var(--color-danger-soft);
  border: 1px solid var(--color-danger);
  color: var(--color-danger-text);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-sm);
}
</style>
