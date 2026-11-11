<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from './stores/user'
import UserAvatar from './components/UserAvatar.vue'

const route = useRoute()
const router = useRouter()
const store = useUserStore()

const showChrome = computed(() => route.path !== '/login')
const navs = [
  { to: '/', label: '首页', match: (p) => p === '/' },
  { to: '/match', label: '旅伴匹配', match: (p) => p.startsWith('/match') },
  { to: '/circle', label: '圈子广场', match: (p) => p.startsWith('/circle') || p.startsWith('/posts') },
  { to: '/teams', label: '我的小队', match: (p) => p.startsWith('/teams') },
]

function isActive(item) {
  return item.match(route.path)
}

function handleCommand(command) {
  if (command === 'logout') {
    store.logout()
    router.push('/login')
  } else if (command === 'profile') {
    router.push('/profile')
  }
}
</script>

<template>
  <div class="app-shell">
    <header v-if="showChrome" class="topbar">
      <div class="topbar-inner">
        <router-link to="/" class="brand">
          <span class="brand-mark"><el-icon><Compass /></el-icon></span>
          <span class="brand-text">
            <b>城院同频旅伴</b>
            <small>先遇见同频的人，再一起出发</small>
          </span>
        </router-link>
        <nav class="nav">
          <router-link
            v-for="item in navs"
            :key="item.to"
            :to="item.to"
            class="nav-link"
            :class="{ active: isActive(item) }"
          >
            {{ item.label }}
          </router-link>
        </nav>
        <div v-if="store.user" class="topbar-user">
          <router-link v-if="store.isAdmin" to="/admin" class="admin-link">管理后台</router-link>
          <el-dropdown trigger="click" @command="handleCommand">
            <span class="user-chip">
              <UserAvatar :user="store.user" :size="32" />
              <span class="user-name">{{ store.user.name }}</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人主页</el-dropdown-item>
                <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </header>

    <main class="app-main">
      <router-view />
    </main>

    <footer v-if="showChrome" class="footer">
      城院同频旅伴 · 大学生结伴旅行社交平台 · 校内试点版本
    </footer>
  </div>
</template>
