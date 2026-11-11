<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'
import UserAvatar from '../components/UserAvatar.vue'

const route = useRoute()
const router = useRouter()
const postId = Number(route.params.id)
const post = ref(null)
const loading = ref(true)
const applyVisible = ref(false)
const applyMessage = ref('')
const reportVisible = ref(false)
const reportReason = ref('')
const acting = ref(false)

const isTeam = computed(() => post.value?.type === 'team')
const requestPending = computed(() => post.value?.my_request?.status === 'pending')
const canApply = computed(
  () =>
    isTeam.value &&
    !post.value?.is_author &&
    !post.value?.is_member &&
    post.value?.status === 'open' &&
    !requestPending.value,
)
const typeLabel = computed(
  () => ({ team: '组队招募', note: '游记攻略', chat: '闲聊' }[post.value?.type] || '帖子'),
)

async function load() {
  loading.value = true
  try {
    post.value = await api.get(`/posts/${postId}`)
  } finally {
    loading.value = false
  }
}

async function apply() {
  if (!applyMessage.value.trim()) {
    ElMessage.warning('写一句申请理由，更容易通过')
    return
  }
  acting.value = true
  try {
    const data = await api.post(`/posts/${postId}/apply`, { message: applyMessage.value })
    ElMessage.success(data.message)
    applyVisible.value = false
    applyMessage.value = ''
    await load()
  } finally {
    acting.value = false
  }
}

async function handleRequest(requestId, action) {
  acting.value = true
  try {
    const data = await api.post(`/requests/${requestId}/handle`, { action })
    ElMessage.success(data.message)
    await load()
  } finally {
    acting.value = false
  }
}

async function closeRecruiting() {
  await ElMessageBox.confirm('停止招募后，其他同学将无法再申请加入。确定吗？', '停止招募', {
    type: 'warning',
    confirmButtonText: '确定停止',
    cancelButtonText: '再想想',
  })
  await api.post(`/posts/${postId}/close`)
  ElMessage.success('已停止招募')
  await load()
}

async function submitReport() {
  if (!reportReason.value.trim()) {
    ElMessage.warning('请填写举报原因')
    return
  }
  await api.post('/reports', { target_type: 'post', target_id: postId, reason: reportReason.value })
  reportVisible.value = false
  reportReason.value = ''
  ElMessage.success('举报已提交，管理员会尽快处理')
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page-narrow">
    <template v-if="post">
      <el-button link @click="router.back()" style="margin-bottom: 16px">
        <el-icon><ArrowLeft /></el-icon> 返回
      </el-button>

      <div class="detail-layout">
        <div class="detail-main">
          <div class="panel panel-pad">
            <div class="detail-top">
              <span class="pill">{{ typeLabel }}</span>
              <span v-if="post.status === 'closed'" class="pill gray">已停止招募</span>
              <span v-if="post.circle" class="pill amber">{{ post.circle }}</span>
            </div>
            <h1 class="detail-title">{{ post.title }}</h1>

            <div v-if="post.destination || post.start_date" class="info-strip">
              <div v-if="post.destination">
                <small>目的地</small>
                <b>{{ post.destination }}</b>
              </div>
              <div v-if="post.start_date">
                <small>出发日期</small>
                <b>{{ post.start_date }}</b>
              </div>
              <div v-if="isTeam">
                <small>行程天数</small>
                <b>{{ post.days }} 天</b>
              </div>
              <div v-if="isTeam">
                <small>人均预算</small>
                <b>¥{{ post.budget }}</b>
              </div>
              <div v-if="isTeam">
                <small>队伍人数</small>
                <b>{{ post.member_count }}/{{ post.max_members }}</b>
              </div>
            </div>

            <div class="detail-body">{{ post.content || '发起人还没有填写详细说明。' }}</div>

            <div v-if="post.tags?.length" class="tag-list" style="margin-top: 20px">
              <span v-for="tag in post.tags" :key="tag" class="tag">{{ tag }}</span>
            </div>

            <div v-if="isTeam" class="divider"></div>

            <template v-if="isTeam">
              <div class="mini-label">小队成员</div>
              <div class="member-row">
                <div v-for="member in post.members || []" :key="member.id" class="member-chip">
                  <UserAvatar :user="member" :size="30" />
                  <span>{{ member.name }}</span>
                </div>
              </div>
            </template>

            <div v-if="post.is_author && post.applicants?.length" class="applicants">
              <div class="mini-label" style="margin-bottom: 12px">入队申请 · {{ post.applicants.length }}</div>
              <div v-for="item in post.applicants" :key="item.id" class="applicant-row">
                <UserAvatar :user="item.applicant" :size="38" />
                <div class="applicant-body">
                  <div class="applicant-name">
                    {{ item.applicant.name }}
                    <span class="muted" style="font-size: 12px">· {{ item.applicant.personality?.title }}</span>
                  </div>
                  <div class="applicant-msg">{{ item.message || '对方没有填写申请理由。' }}</div>
                  <div class="tag-list" style="margin-top: 6px">
                    <span v-for="tag in (item.applicant.profile?.interests || []).slice(0, 3)" :key="tag" class="tag">{{ tag }}</span>
                  </div>
                </div>
                <div class="applicant-actions">
                  <template v-if="item.status === 'pending'">
                    <el-button size="small" type="primary" :loading="acting" @click="handleRequest(item.id, 'approve')">通过</el-button>
                    <el-button size="small" :loading="acting" @click="handleRequest(item.id, 'reject')">拒绝</el-button>
                  </template>
                  <span v-else-if="item.status === 'approved'" class="pill">已通过</span>
                  <span v-else class="pill gray">已拒绝</span>
                </div>
              </div>
            </div>

            <div class="detail-actions">
              <template v-if="isTeam">
                <el-button v-if="post.is_member" type="primary" size="large" @click="router.push(`/teams/${post.team_id}`)">
                  进入小队空间
                </el-button>
                <el-button v-else-if="requestPending" size="large" disabled>申请审核中</el-button>
                <el-button v-else-if="canApply" type="primary" size="large" @click="applyVisible = true">
                  申请加入小队
                </el-button>
                <span v-else-if="post.status === 'closed'" class="muted">该队伍已停止招募</span>
                <el-button v-if="post.is_author && post.status === 'open'" size="large" @click="closeRecruiting">
                  停止招募
                </el-button>
              </template>
              <el-button v-if="!post.is_author" link type="danger" @click="reportVisible = true">举报内容</el-button>
            </div>
          </div>
        </div>

        <aside class="detail-side">
          <div class="panel panel-pad author-card">
            <UserAvatar :user="post.author" :size="64" />
            <h3>{{ post.author.name }}</h3>
            <p class="muted" style="font-size: 12px">{{ post.author.personality?.title }}</p>
            <p class="author-bio">{{ post.author.bio || '这位同学还没有写简介。' }}</p>
            <div class="tag-list">
              <span v-for="tag in (post.author.profile?.interests || []).slice(0, 4)" :key="tag" class="tag">{{ tag }}</span>
            </div>
            <el-button style="width: 100%; margin-top: 16px" @click="router.push(`/users/${post.author.id}`)">
              查看发起人主页
            </el-button>
          </div>
          <div class="panel panel-pad side-tip">
            <div class="mini-label">结伴小提示</div>
            <p>先在小队聊天里确认作息与预算，再决定是否同行。出行前把行程和费用记录在小队空间，能减少很多误会。</p>
          </div>
        </aside>
      </div>

      <el-dialog v-model="applyVisible" title="申请加入小队" width="460px">
        <p class="muted" style="font-size: 13px; margin-bottom: 12px">
          简单介绍你的相关经验、时间和期待，发起人会更容易通过。
        </p>
        <el-input v-model="applyMessage" type="textarea" :rows="4" maxlength="300" show-word-limit
          placeholder="例如：有过两次徒步经验，周六全天有空，可以负责拍照。" />
        <template #footer>
          <el-button @click="applyVisible = false">取消</el-button>
          <el-button type="primary" :loading="acting" @click="apply">发送申请</el-button>
        </template>
      </el-dialog>

      <el-dialog v-model="reportVisible" title="举报内容" width="440px">
        <el-input v-model="reportReason" type="textarea" :rows="3" maxlength="300" show-word-limit
          placeholder="请说明举报原因，管理员会人工复核。" />
        <template #footer>
          <el-button @click="reportVisible = false">取消</el-button>
          <el-button type="danger" @click="submitReport">提交举报</el-button>
        </template>
      </el-dialog>
    </template>
  </div>
</template>

<style scoped>
.detail-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 290px;
  gap: 20px;
  align-items: start;
}

.detail-top {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.detail-title {
  font-size: 27px;
  line-height: 1.45;
  margin: 14px 0 18px;
  letter-spacing: 0.5px;
}

.info-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 28px;
  background: var(--bg-soft);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 14px 18px;
}

.info-strip small {
  display: block;
  font-size: 11px;
  color: var(--ink-faint);
  margin-bottom: 4px;
}

.info-strip b {
  font-size: 14px;
  color: var(--ink);
}

.detail-body {
  margin-top: 22px;
  font-size: 14px;
  line-height: 2;
  color: var(--ink-soft);
  white-space: pre-wrap;
}

.member-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 12px;
}

.member-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--bg-soft);
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 4px 12px 4px 4px;
  font-size: 13px;
}

.applicants {
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px dashed var(--line);
}

.applicant-row {
  display: flex;
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1px dashed var(--line);
  align-items: flex-start;
}

.applicant-row:last-child {
  border-bottom: none;
}

.applicant-body {
  flex: 1;
  min-width: 0;
}

.applicant-name {
  font-size: 14px;
  font-weight: 600;
}

.applicant-msg {
  font-size: 13px;
  color: var(--ink-soft);
  margin-top: 5px;
  line-height: 1.6;
}

.applicant-actions {
  display: flex;
  gap: 6px;
  align-items: center;
}

.detail-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 24px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
  flex-wrap: wrap;
}

.detail-side {
  display: flex;
  flex-direction: column;
  gap: 16px;
  position: sticky;
  top: 88px;
}

.author-card {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.author-bio {
  font-size: 12px;
  color: var(--ink-soft);
  line-height: 1.7;
}

.side-tip p {
  font-size: 12px;
  color: var(--ink-soft);
  line-height: 1.8;
  margin-top: 10px;
}

@media (max-width: 900px) {
  .detail-layout {
    grid-template-columns: 1fr;
  }

  .detail-side {
    position: static;
  }
}
</style>
