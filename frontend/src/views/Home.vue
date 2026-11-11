<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import { useUserStore } from '../stores/user'
import UserAvatar from '../components/UserAvatar.vue'
import PostCard from '../components/PostCard.vue'

const router = useRouter()
const store = useUserStore()
const recommendations = ref([])
const posts = ref([])
const keyword = ref('')
const loading = ref(true)

const greeting = computed(() => {
  const hour = new Date().getHours()
  const word = hour < 11 ? '早上好' : hour < 14 ? '中午好' : hour < 18 ? '下午好' : '晚上好'
  return `${word}，${store.user?.name || '同学'}`
})

async function load() {
  loading.value = true
  try {
    const [matchData, postData] = await Promise.all([
      api.get('/match/recommend'),
      api.get('/posts', { params: { type: 'team', page_size: 4 } }),
    ])
    recommendations.value = matchData.items.slice(0, 3)
    posts.value = postData.items
  } finally {
    loading.value = false
  }
}

function search() {
  router.push({ path: '/circle', query: keyword.value ? { keyword: keyword.value } : {} })
}

onMounted(load)
</script>

<template>
  <div class="page">
    <section class="hero">
      <div class="hero-content">
        <div class="hero-eyebrow">CAMPUS · TRAVEL · SOCIAL</div>
        <h1>先遇见<span>同频的人</span><br />再一起出发</h1>
        <p>
          学号认证的城院结伴旅行社区。用旅行标签找到合拍旅伴，在专属小队空间里聊天、排行程、AA 记账，一起把周末过成远方。
        </p>
        <div class="hero-search">
          <el-input v-model="keyword" size="large" placeholder="想去哪里？搜索目的地、组队帖或游记" clearable @keyup.enter="search">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-button type="warning" size="large" @click="search">搜索</el-button>
        </div>
      </div>
    </section>

    <div class="entry-grid">
      <router-link to="/match" class="entry-card">
        <span class="entry-icon"><el-icon><Connection /></el-icon></span>
        <div>
          <h3>寻找旅伴</h3>
          <p>按标签与节奏计算契合度</p>
        </div>
        <el-icon class="arrow"><ArrowRight /></el-icon>
      </router-link>
      <router-link to="/teams" class="entry-card">
        <span class="entry-icon"><el-icon><OfficeBuilding /></el-icon></span>
        <div>
          <h3>我的小队</h3>
          <p>聊天、行程、记账一站式协作</p>
        </div>
        <el-icon class="arrow"><ArrowRight /></el-icon>
      </router-link>
      <router-link to="/circle" class="entry-card">
        <span class="entry-icon"><el-icon><Grid /></el-icon></span>
        <div>
          <h3>圈子广场</h3>
          <p>组队招募、游记攻略与闲聊</p>
        </div>
        <el-icon class="arrow"><ArrowRight /></el-icon>
      </router-link>
    </div>

    <div class="section-title">
      <h2>{{ greeting }}，今天想和谁同频？</h2>
      <router-link to="/match" class="more">查看全部推荐 →</router-link>
    </div>

    <div v-loading="loading" class="grid grid-3">
      <div v-for="user in recommendations" :key="user.id" class="match-card">
        <div class="match-head">
          <UserAvatar :user="user" :size="48" />
          <div>
            <h3>{{ user.name }}</h3>
            <div class="sub">{{ user.personality?.title }} · {{ user.profile?.pace }}节奏</div>
          </div>
          <div class="score-badge">
            <b>{{ user.score }}</b>
            <small>契合度</small>
          </div>
        </div>
        <div class="tag-list">
          <span v-for="tag in [...(user.profile?.interests || []), ...(user.profile?.travel_types || [])].slice(0, 4)" :key="tag" class="tag">
            {{ tag }}
          </span>
        </div>
        <ul class="reason-list">
          <li v-for="reason in user.reasons.slice(0, 2)" :key="reason">
            <span class="reason-dot"></span>{{ reason }}
          </li>
        </ul>
        <div class="match-actions">
          <el-button size="small" @click="router.push(`/users/${user.id}`)">查看主页</el-button>
          <el-button size="small" type="primary" @click="router.push({ path: '/publish', query: { partner: user.id, name: user.name } })">
            邀请一起出发
          </el-button>
        </div>
      </div>
      <div v-if="!loading && !recommendations.length" class="empty panel" style="grid-column: 1 / -1">
        还没有推荐的旅伴，先去完善你的旅行标签吧。
      </div>
    </div>

    <div class="section-title">
      <h2>正在招募的小队</h2>
      <router-link to="/circle" class="more">进入圈子广场 →</router-link>
    </div>

    <div v-loading="loading" class="grid grid-2">
      <PostCard v-for="post in posts" :key="post.id" :post="post" />
    </div>
  </div>
</template>
