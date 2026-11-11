<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'
import UserAvatar from '../components/UserAvatar.vue'

const overview = ref(null)
const allUsers = ref([])
const loading = ref(true)
const tab = ref('pending')
const statusFilter = ref('')

const statusMap = {
  approved: { label: '已认证', cls: 'pill' },
  pending: { label: '待审核', cls: 'pill amber' },
  rejected: { label: '已拒绝', cls: 'pill gray' },
  banned: { label: '已限制', cls: 'pill gray' },
}

const reportTypeMap = { user: '用户', post: '帖子', message: '消息' }

const stats = computed(() => overview.value?.stats || {})
const pendingUsers = computed(() => overview.value?.pending_users || [])
const reports = computed(() => overview.value?.reports || [])

async function loadOverview() {
  loading.value = true
  try {
    overview.value = await api.get('/admin/overview')
  } finally {
    loading.value = false
  }
}

async function loadAllUsers() {
  loading.value = true
  try {
    const data = await api.get('/admin/users', {
      params: { status: statusFilter.value || undefined },
    })
    allUsers.value = data.items
  } finally {
    loading.value = false
  }
}

function switchTab(next) {
  tab.value = next
  if (next === 'users') loadAllUsers()
}

async function reviewUser(user, action) {
  const actionLabel = { approve: '通过认证', reject: '拒绝认证', ban: '限制账号', unban: '解除限制' }[action]
  await ElMessageBox.confirm(`确定对「${user.name}」执行「${actionLabel}」吗？`, '账号操作', { type: 'warning' })
  await api.post(`/admin/users/${user.id}/review`, { action })
  ElMessage.success('操作成功')
  await loadOverview()
  if (tab.value === 'users') await loadAllUsers()
}

async function handleReport(report, action) {
  const actionLabel = { dismiss: '驳回举报', remove_post: '下架帖子', ban_user: '限制被举报账号' }[action]
  await ElMessageBox.confirm(`确定执行「${actionLabel}」吗？`, '处理举报', { type: 'warning' })
  await api.post(`/admin/reports/${report.id}/handle`, { action })
  ElMessage.success('举报已处理')
  await loadOverview()
}

async function filterUsers() {
  await loadAllUsers()
}

onMounted(loadOverview)
</script>

<template>
  <div v-loading="loading" class="page">
    <div class="page-head">
      <div>
        <h1>平台管理后台</h1>
        <p>学籍认证审核、举报处理与账号权限管控。</p>
      </div>
      <span class="pill amber">管理员权限</span>
    </div>

    <div class="admin-stats">
      <div class="admin-stat"><small>认证学生</small><b>{{ stats.users }}</b></div>
      <div class="admin-stat"><small>待审核学籍</small><b>{{ stats.pending }}</b></div>
      <div class="admin-stat"><small>小队总数</small><b>{{ stats.teams }}</b></div>
      <div class="admin-stat"><small>帖子总数</small><b>{{ stats.posts }}</b></div>
      <div class="admin-stat"><small>待处理举报</small><b>{{ stats.reports }}</b></div>
      <div class="admin-stat"><small>小队成员关系</small><b>{{ stats.members }}</b></div>
    </div>

    <div class="admin-tabs">
      <el-button :type="tab === 'pending' ? 'primary' : 'default'" @click="switchTab('pending')">
        学籍审核 <span v-if="stats.pending">（{{ stats.pending }}）</span>
      </el-button>
      <el-button :type="tab === 'reports' ? 'primary' : 'default'" @click="switchTab('reports')">
        举报处理 <span v-if="stats.reports">（{{ stats.reports }}）</span>
      </el-button>
      <el-button :type="tab === 'users' ? 'primary' : 'default'" @click="switchTab('users')">用户管理</el-button>
    </div>

    <div v-if="tab === 'pending'" class="panel panel-pad">
      <h3 style="font-size: 16px; margin-bottom: 14px">待审核注册申请</h3>
      <div v-if="!pendingUsers.length" class="empty">目前没有待审核的学籍申请。</div>
      <div v-for="user in pendingUsers" :key="user.id" class="user-row">
        <UserAvatar :user="user" :size="42" />
        <div class="user-body">
          <div class="user-title">
            <b>{{ user.name }}</b>
            <span class="muted" style="font-size: 12px">学号 {{ user.student_no }}</span>
            <span class="muted" style="font-size: 12px">{{ user.created_at.slice(0, 16).replace('T', ' ') }} 提交</span>
          </div>
          <div class="tag-list" style="margin-top: 6px">
            <span v-for="tag in [...(user.profile?.travel_types || []), ...(user.profile?.interests || [])]" :key="tag" class="tag">{{ tag }}</span>
            <span v-if="!user.profile?.travel_types?.length && !user.profile?.interests?.length" class="muted" style="font-size: 12px">未填写旅行标签</span>
          </div>
        </div>
        <div style="display: flex; gap: 8px">
          <el-button size="small" type="primary" @click="reviewUser(user, 'approve')">通过</el-button>
          <el-button size="small" @click="reviewUser(user, 'reject')">拒绝</el-button>
        </div>
      </div>
    </div>

    <div v-else-if="tab === 'reports'" class="panel panel-pad">
      <h3 style="font-size: 16px; margin-bottom: 14px">待处理举报</h3>
      <div v-if="!reports.length" class="empty">目前没有待处理举报。</div>
      <el-table v-else :data="reports" style="width: 100%">
        <el-table-column label="类型" width="80">
          <template #default="{ row }">{{ reportTypeMap[row.target_type] }}</template>
        </el-table-column>
        <el-table-column prop="target_name" label="被举报对象" min-width="150" />
        <el-table-column prop="reason" label="举报原因" min-width="200" />
        <el-table-column label="举报人" width="110">
          <template #default="{ row }">{{ row.reporter?.name }}</template>
        </el-table-column>
        <el-table-column label="提交时间" width="150">
          <template #default="{ row }">{{ row.created_at.slice(0, 16).replace('T', ' ') }}</template>
        </el-table-column>
        <el-table-column label="操作" width="220">
          <template #default="{ row }">
            <el-button size="small" @click="handleReport(row, 'dismiss')">驳回</el-button>
            <el-button v-if="row.target_type === 'post'" size="small" type="warning" @click="handleReport(row, 'remove_post')">下架</el-button>
            <el-button v-else-if="row.target_type === 'user'" size="small" type="danger" @click="handleReport(row, 'ban_user')">限制账号</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div v-else class="panel panel-pad">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; gap: 12px; flex-wrap: wrap">
        <h3 style="font-size: 16px">用户管理</h3>
        <div style="display: flex; gap: 8px">
          <el-select v-model="statusFilter" placeholder="全部状态" clearable style="width: 150px" @change="filterUsers">
            <el-option label="已认证" value="approved" />
            <el-option label="待审核" value="pending" />
            <el-option label="已拒绝" value="rejected" />
            <el-option label="已限制" value="banned" />
          </el-select>
          <el-button @click="loadAllUsers">刷新</el-button>
        </div>
      </div>
      <el-table :data="allUsers" style="width: 100%">
        <el-table-column label="用户" min-width="180">
          <template #default="{ row }">
            <div style="display: flex; align-items: center; gap: 8px">
              <UserAvatar :user="row" :size="30" />
              <div>
                <div style="font-size: 13px">{{ row.name }}</div>
                <div class="muted" style="font-size: 11px">学号 {{ row.student_no }}</div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="信誉" width="90">
          <template #default="{ row }">{{ row.reputation?.score }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <span :class="statusMap[row.status]?.cls">{{ statusMap[row.status]?.label }}</span>
          </template>
        </el-table-column>
        <el-table-column label="注册时间" width="150">
          <template #default="{ row }">{{ row.created_at.slice(0, 10) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button
              v-if="row.status !== 'banned'"
              size="small"
              type="danger"
              @click="reviewUser(row, 'ban')"
            >
              限制账号
            </el-button>
            <el-button v-else size="small" @click="reviewUser(row, 'unban')">解除限制</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<style scoped>
.user-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1px dashed var(--line);
}

.user-row:last-child {
  border-bottom: none;
}

.user-body {
  flex: 1;
  min-width: 0;
}

.user-title {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
</style>
