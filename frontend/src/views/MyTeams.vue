<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import UserAvatar from '../components/UserAvatar.vue'

const router = useRouter()
const applications = ref([])
const teams = ref([])
const loading = ref(true)
const acting = ref(false)

const pendingApplications = computed(() => applications.value.filter((item) => item.status === 'pending'))
const historyApplications = computed(() => applications.value.filter((item) => item.status !== 'pending'))

async function load() {
  loading.value = true
  try {
    const [appData, teamData] = await Promise.all([
      api.get('/posts/mine/applications'),
      api.get('/teams/mine'),
    ])
    applications.value = appData.items
    teams.value = teamData.items
  } finally {
    loading.value = false
  }
}

async function handle(item, action) {
  acting.value = true
  try {
    const data = await api.post(`/requests/${item.id}/handle`, { action })
    ElMessage.success(data.message)
    await load()
  } finally {
    acting.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page">
    <div class="page-head">
      <div>
        <h1>我的小队</h1>
        <p>处理入队申请，进入小队空间继续聊天、排行程和记账。</p>
      </div>
      <el-button type="primary" size="large" @click="router.push('/publish')">发起新的组队</el-button>
    </div>

    <div class="panel panel-pad">
      <div class="section-head">
        <h2>收到的入队申请</h2>
        <span class="pill amber">{{ pendingApplications.length }} 条待处理</span>
      </div>

      <div v-if="pendingApplications.length" class="apply-list">
        <div v-for="item in pendingApplications" :key="item.id" class="apply-row">
          <UserAvatar :user="item.applicant" :size="42" />
          <div class="apply-body">
            <div class="apply-title">
              <b>{{ item.applicant.name }}</b>
              <span class="muted">申请加入</span>
              <router-link :to="`/posts/${item.post_id}`" class="apply-post">{{ item.post_title }}</router-link>
            </div>
            <p class="apply-msg">{{ item.message || '对方没有填写申请理由。' }}</p>
            <div class="tag-list">
              <span v-for="tag in (item.applicant.profile?.interests || []).slice(0, 4)" :key="tag" class="tag">{{ tag }}</span>
            </div>
          </div>
          <div class="apply-actions">
            <el-button size="small" type="primary" :loading="acting" @click="handle(item, 'approve')">通过</el-button>
            <el-button size="small" :loading="acting" @click="handle(item, 'reject')">拒绝</el-button>
          </div>
        </div>
      </div>
      <div v-else class="empty" style="padding: 28px 0">
        暂时没有待处理的申请。
      </div>

      <template v-if="historyApplications.length">
        <div class="divider"></div>
        <div class="mini-label">历史申请</div>
        <div class="history-row" v-for="item in historyApplications.slice(0, 6)" :key="item.id">
          <span>{{ item.applicant.name }} · {{ item.post_title }}</span>
          <span :class="item.status === 'approved' ? 'pill' : 'pill gray'">
            {{ item.status === 'approved' ? '已通过' : '已拒绝' }}
          </span>
        </div>
      </template>
    </div>

    <div class="section-title">
      <h2>我参与的小队</h2>
      <span class="muted" style="font-size: 13px">共 {{ teams.length }} 支</span>
    </div>

    <div class="grid grid-3">
      <div v-for="team in teams" :key="team.id" class="team-card" @click="router.push(`/teams/${team.id}`)">
        <div class="team-card-head">
          <span class="pill" :class="{ amber: team.status === 'finished' }">
            {{ team.status === 'finished' ? '行程已结束' : '进行中' }}
          </span>
          <span v-if="team.is_leader" class="pill gray">我是发起人</span>
        </div>
        <h3>{{ team.name }}</h3>
        <div class="post-meta">
          <span><el-icon><Location /></el-icon>{{ team.destination }}</span>
          <span v-if="team.start_date"><el-icon><Calendar /></el-icon>{{ team.start_date }}</span>
        </div>
        <p class="last-msg">{{ team.last_message || '还没有聊天消息，进去打个招呼吧。' }}</p>
        <div class="team-card-foot">
          <div class="author-line">
            <UserAvatar :user="team.leader" :size="26" />
            <span>{{ team.leader?.name }}</span>
          </div>
          <span class="muted" style="font-size: 12px">{{ team.member_count }} 人 · 进入 →</span>
        </div>
      </div>
      <div v-if="!teams.length" class="empty panel" style="grid-column: 1 / -1">
        还没有加入任何小队，去圈子广场看看正在招募的计划吧。
      </div>
    </div>
  </div>
</template>

<style scoped>
.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}

.section-head h2 {
  font-size: 17px;
}

.apply-row {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 16px 0;
  border-bottom: 1px dashed var(--line);
}

.apply-row:last-child {
  border-bottom: none;
}

.apply-body {
  flex: 1;
  min-width: 0;
}

.apply-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  flex-wrap: wrap;
}

.apply-post {
  color: var(--teal);
  font-size: 13px;
}

.apply-msg {
  font-size: 13px;
  color: var(--ink-soft);
  margin: 6px 0;
  line-height: 1.6;
}

.apply-actions {
  display: flex;
  gap: 6px;
}

.history-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 13px;
  color: var(--ink-soft);
  padding: 8px 0;
}

.team-card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 20px;
  cursor: pointer;
  transition: all 0.2s ease;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.team-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow);
}

.team-card-head {
  display: flex;
  gap: 6px;
}

.team-card h3 {
  font-size: 16px;
  line-height: 1.5;
}

.last-msg {
  font-size: 12px;
  color: var(--ink-faint);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.team-card-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 10px;
  border-top: 1px dashed var(--line);
}
</style>
