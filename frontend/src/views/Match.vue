<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import { useUserStore } from '../stores/user'
import UserAvatar from '../components/UserAvatar.vue'

const router = useRouter()
const store = useUserStore()
const items = ref([])
const loading = ref(true)
const paceFilter = ref('')
const budgetFilter = ref('')
const interestFilter = ref('')

const filtered = computed(() =>
  items.value.filter((user) => {
    const profile = user.profile || {}
    if (paceFilter.value && profile.pace !== paceFilter.value) return false
    if (budgetFilter.value && profile.budget !== budgetFilter.value) return false
    if (interestFilter.value) {
      const text = `${(profile.interests || []).join(' ')} ${(profile.travel_types || []).join(' ')}`
      if (!text.includes(interestFilter.value)) return false
    }
    return true
  }),
)

const myProfile = computed(() => store.user?.profile || {})

async function load() {
  loading.value = true
  try {
    const data = await api.get('/match/recommend')
    items.value = data.items
  } finally {
    loading.value = false
  }
}

function invite(user) {
  router.push({ path: '/publish', query: { partner: user.id, name: user.name } })
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1>旅伴匹配</h1>
        <p>根据旅行方式、兴趣、节奏与预算计算契合度，找到真正同频的出行伙伴。</p>
      </div>
      <div class="tag-list">
        <span class="pill">我的节奏：{{ myProfile.pace || '未设置' }}</span>
        <span class="pill amber">我的预算：{{ myProfile.budget || '未设置' }}</span>
      </div>
    </div>

    <div class="panel panel-pad filter-bar">
      <el-select v-model="paceFilter" placeholder="出行节奏" clearable style="width: 150px">
        <el-option label="悠闲" value="悠闲" />
        <el-option label="适中" value="适中" />
        <el-option label="紧凑" value="紧凑" />
      </el-select>
      <el-select v-model="budgetFilter" placeholder="预算档位" clearable style="width: 150px">
        <el-option label="经济" value="经济" />
        <el-option label="适中" value="适中" />
        <el-option label="品质" value="品质" />
      </el-select>
      <el-input v-model="interestFilter" placeholder="兴趣关键词，例如 摄影 / 露营" clearable style="width: 240px">
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <span class="muted" style="font-size: 13px">共 {{ filtered.length }} 位同频候选</span>
    </div>

    <div v-loading="loading" class="grid grid-3" style="margin-top: 20px">
      <div v-for="user in filtered" :key="user.id" class="match-card">
        <div class="match-head">
          <UserAvatar :user="user" :size="52" />
          <div>
            <h3>{{ user.name }}</h3>
            <div class="sub">{{ user.personality?.title }} · {{ user.profile?.pace }}</div>
          </div>
          <div class="score-badge">
            <b>{{ user.score }}</b>
            <small>契合度</small>
          </div>
        </div>

        <p style="font-size: 13px; color: var(--ink-soft); line-height: 1.7">
          {{ user.bio || '这位同学还没有写个人简介。' }}
        </p>

        <div class="tag-list">
          <span v-for="tag in [...(user.profile?.interests || []), ...(user.profile?.travel_types || [])].slice(0, 5)" :key="tag" class="tag">
            {{ tag }}
          </span>
        </div>

        <ul class="reason-list">
          <li v-for="reason in user.reasons" :key="reason">
            <span class="reason-dot"></span>{{ reason }}
          </li>
        </ul>

        <div class="match-meta">
          <span class="pill">{{ user.reputation?.level }}</span>
          <span class="muted" style="font-size: 12px">信誉 {{ user.reputation?.score }} · {{ user.reputation?.count }} 条评价</span>
        </div>

        <div class="match-actions">
          <el-button size="small" @click="router.push(`/users/${user.id}`)">查看主页</el-button>
          <el-button size="small" type="primary" @click="invite(user)">邀请一起出发</el-button>
        </div>
      </div>
      <div v-if="!loading && !filtered.length" class="empty panel" style="grid-column: 1 / -1">
        没有符合条件的旅伴，换个筛选条件试试。
      </div>
    </div>
  </div>
</template>

<style scoped>
.filter-bar {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  padding: 18px 22px;
}

.match-meta {
  display: flex;
  align-items: center;
  gap: 10px;
}
</style>
