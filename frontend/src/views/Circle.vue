<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'
import PostCard from '../components/PostCard.vue'

const route = useRoute()
const activeType = ref(route.query.type || '')
const activeCircle = ref('')
const keyword = ref(route.query.keyword || '')
const posts = ref([])
const loading = ref(false)

const types = [
  { value: '', label: '全部' },
  { value: 'team', label: '组队招募' },
  { value: 'note', label: '游记攻略' },
  { value: 'chat', label: '闲聊' },
]
const circles = ['山野户外', '城市漫游', '海岛度假', '美食探店', '摄影旅行', '闲聊']

async function load() {
  loading.value = true
  try {
    const data = await api.get('/posts', {
      params: {
        type: activeType.value || undefined,
        circle: activeCircle.value || undefined,
        keyword: keyword.value || undefined,
        page_size: 50,
      },
    })
    posts.value = data.items
  } finally {
    loading.value = false
  }
}

watch([activeType, activeCircle], load)

function chooseCircle(circle) {
  activeCircle.value = activeCircle.value === circle ? '' : circle
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h1>圈子广场</h1>
        <p>组队招募、游记攻略和校园闲聊，都在这里发生。</p>
      </div>
      <el-button type="primary" size="large" @click="$router.push('/publish')">
        <el-icon style="margin-right: 6px"><EditPen /></el-icon>发布内容
      </el-button>
    </div>

    <div class="panel panel-pad">
      <div class="filter-tabs">
        <button
          v-for="item in types"
          :key="item.value"
          :class="{ active: activeType === item.value }"
          @click="activeType = item.value"
        >
          {{ item.label }}
        </button>
      </div>
      <div class="circle-row">
        <span class="mini-label">圈子</span>
        <button
          v-for="circle in circles"
          :key="circle"
          class="circle-chip"
          :class="{ active: activeCircle === circle }"
          @click="chooseCircle(circle)"
        >
          {{ circle }}
        </button>
      </div>
      <div class="search-row">
        <el-input v-model="keyword" placeholder="搜索标题、内容或目的地" clearable style="max-width: 360px" @keyup.enter="load">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button @click="load">搜索</el-button>
      </div>
    </div>

    <div v-loading="loading" class="grid grid-2" style="margin-top: 20px">
      <PostCard v-for="post in posts" :key="post.id" :post="post" />
      <div v-if="!loading && !posts.length" class="empty panel" style="grid-column: 1 / -1">
        这个圈子里还没有内容，成为第一个发布的人吧。
      </div>
    </div>
  </div>
</template>

<style scoped>
.filter-tabs {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  border-bottom: 1px solid var(--line);
  padding-bottom: 14px;
}

.filter-tabs button {
  border: none;
  background: transparent;
  padding: 7px 16px;
  border-radius: 9px;
  font-size: 14px;
  color: var(--ink-soft);
  cursor: pointer;
  font-family: inherit;
}

.filter-tabs button.active {
  background: var(--teal-soft);
  color: var(--teal-deep);
  font-weight: 600;
}

.circle-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 16px;
}

.circle-chip {
  border: 1px solid var(--line);
  background: var(--bg-soft);
  color: var(--ink-soft);
  font-size: 12px;
  padding: 5px 12px;
  border-radius: 999px;
  cursor: pointer;
  font-family: inherit;
  transition: all 0.18s ease;
}

.circle-chip.active {
  background: var(--teal);
  border-color: var(--teal);
  color: #fff;
}

.search-row {
  display: flex;
  gap: 10px;
  margin-top: 16px;
}
</style>
