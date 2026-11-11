import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from './stores/user'

const routes = [
  { path: '/login', name: 'login', component: () => import('./views/Login.vue'), meta: { public: true } },
  { path: '/', name: 'home', component: () => import('./views/Home.vue'), meta: { requiresAuth: true } },
  { path: '/match', name: 'match', component: () => import('./views/Match.vue'), meta: { requiresAuth: true } },
  { path: '/circle', name: 'circle', component: () => import('./views/Circle.vue'), meta: { requiresAuth: true } },
  { path: '/publish', name: 'publish', component: () => import('./views/Publish.vue'), meta: { requiresAuth: true } },
  { path: '/posts/:id', name: 'post-detail', component: () => import('./views/PostDetail.vue'), meta: { requiresAuth: true } },
  { path: '/teams', name: 'teams', component: () => import('./views/MyTeams.vue'), meta: { requiresAuth: true } },
  { path: '/teams/:id', name: 'team-room', component: () => import('./views/TeamRoom.vue'), meta: { requiresAuth: true } },
  { path: '/profile', name: 'profile', component: () => import('./views/Profile.vue'), meta: { requiresAuth: true } },
  { path: '/users/:id', name: 'user-profile', component: () => import('./views/UserProfile.vue'), meta: { requiresAuth: true } },
  { path: '/admin', name: 'admin', component: () => import('./views/Admin.vue'), meta: { requiresAuth: true, admin: true } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  const store = useUserStore()
  if (to.meta.requiresAuth && !store.token) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.path === '/login' && store.token) {
    return '/'
  }
  if (store.token && !store.user) {
    try {
      await store.fetchMe()
    } catch {
      store.logout()
      return { path: '/login' }
    }
  }
  if (to.meta.admin && !store.isAdmin) {
    return '/'
  }
  return true
})

export default router
