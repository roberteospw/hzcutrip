<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import UserAvatar from '../components/UserAvatar.vue'
import PersonalityCard from '../components/PersonalityCard.vue'

const route = useRoute()
const router = useRouter()
const userId = Number(route.params.id)
const profile = ref(null)
const loading = ref(true)
const reportVisible = ref(false)
const reportReason = ref('')

async function load() {
  loading.value = true
  try {
    profile.value = await api.get(`/users/${userId}`)
  } finally {
    loading.value = false
  }
}

function invite() {
  router.push({ path: '/publish', query: { partner: profile.value.id, name: profile.value.name } })
}

async function submitReport() {
  if (!reportReason.value.trim()) {
    ElMessage.warning('请填写举报原因')
    return
  }
  await api.post('/reports', { target_type: 'user', target_id: userId, reason: reportReason.value })
  reportVisible.value = false
  reportReason.value = ''
  ElMessage.success('举报已提交，管理员会尽快处理')
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page-narrow">
    <template v-if="profile">
      <el-button link @click="router.back()" style="margin-bottom: 16px">
        <el-icon><ArrowLeft /></el-icon> 返回
      </el-button>

      <div class="profile-hero">
        <div class="profile-side">
          <PersonalityCard :user="profile" />
          <div class="panel panel-pad" style="display: flex; flex-direction: column; gap: 12px; align-items: center; text-align: center">
            <UserAvatar :user="profile" :size="72" />
            <div>
              <h2 style="font-size: 21px">{{ profile.name }}</h2>
              <p class="muted" style="font-size: 12px; margin-top: 4px">
                城院学生 · {{ (profile.joined_at || '').slice(0, 10) }} 加入
              </p>
            </div>
            <p style="font-size: 13px; color: var(--ink-soft); line-height: 1.8">
              {{ profile.bio || '这位同学还没有写个人简介。' }}
            </p>
            <div class="tag-list" style="justify-content: center">
              <span v-for="tag in [...(profile.profile?.travel_types || []), ...(profile.profile?.interests || [])]" :key="tag" class="tag">
                {{ tag }}
              </span>
            </div>
            <el-button type="primary" style="width: 100%" @click="invite">邀请一起出发</el-button>
          </div>
        </div>

        <div class="profile-main">
          <div class="panel panel-pad">
            <div class="reputation-head">
              <div>
                <div class="mini-label">旅行信誉</div>
                <div class="reputation-score">{{ profile.reputation?.score }}</div>
                <span class="pill">{{ profile.reputation?.level }}</span>
              </div>
              <div class="stat-grid" style="flex: 1; max-width: 260px">
                <div class="stat">
                  <b>{{ profile.teams_count }}</b>
                  <small>参与小队</small>
                </div>
                <div class="stat">
                  <b>{{ profile.reputation?.count }}</b>
                  <small>收到评价</small>
                </div>
                <div class="stat">
                  <b>{{ profile.profile?.pace }}</b>
                  <small>出行节奏</small>
                </div>
              </div>
            </div>
            <div class="info-row" style="margin-top: 8px">
              <span>预算档位</span><b>{{ profile.profile?.budget || '未设置' }}</b>
            </div>
            <div class="info-row">
              <span>偏好出行方式</span><b>{{ (profile.profile?.travel_types || []).join('、') || '未设置' }}</b>
            </div>
          </div>

          <div class="panel panel-pad" style="margin-top: 18px">
            <div class="section-head">
              <h3 style="font-size: 16px">队友评价</h3>
              <span class="muted" style="font-size: 12px">匿名展示</span>
            </div>
            <div v-if="!profile.reviews?.length" class="empty" style="padding: 26px 0">
              还没有评价记录。
            </div>
            <div v-for="review in profile.reviews" :key="review.id" class="review-item">
              <div class="review-head">
                <span class="pill" :class="review.positive ? '' : 'amber'">{{ review.positive ? '正向评价' : '负向评价' }}</span>
                <span class="muted" style="font-size: 12px">来自匿名队友</span>
              </div>
              <div class="review-body">{{ review.comment || '这位队友没有填写文字评价。' }}</div>
              <div class="tag-list" style="margin-top: 8px">
                <span v-for="tag in review.tags" :key="tag" class="tag">{{ tag }}</span>
              </div>
            </div>
            <el-button link type="danger" style="margin-top: 14px" @click="reportVisible = true">举报该用户</el-button>
          </div>
        </div>
      </div>

      <el-dialog v-model="reportVisible" title="举报用户" width="440px">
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
.reputation-head {
  display: flex;
  align-items: center;
  gap: 24px;
  flex-wrap: wrap;
}

.reputation-score {
  font-size: 42px;
  color: var(--teal);
  line-height: 1.1;
  margin: 6px 0;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}
</style>
