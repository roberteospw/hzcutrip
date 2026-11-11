<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import { useUserStore } from '../stores/user'
import UserAvatar from '../components/UserAvatar.vue'
import PersonalityCard from '../components/PersonalityCard.vue'

const router = useRouter()
const store = useUserStore()
const publicProfile = ref(null)
const teams = ref([])
const loading = ref(true)
const editVisible = ref(false)
const saving = ref(false)

const form = reactive({
  name: '',
  bio: '',
  avatar: '',
  travel_types: [],
  interests: [],
  pace: '适中',
  budget: '适中',
})

const travelOptions = ['徒步', '露营', '骑行', 'City Walk', '海岛', '潜水', '自驾', '摄影']
const interestOptions = ['摄影', '美食', '音乐', '徒步', '露营', '骑行', '潜水', '日出', '探店', '演出']

async function load() {
  loading.value = true
  try {
    await store.fetchMe()
    const [profileData, teamData] = await Promise.all([
      api.get(`/users/${store.user.id}`),
      api.get('/teams/mine'),
    ])
    publicProfile.value = profileData
    teams.value = teamData.items
  } finally {
    loading.value = false
  }
}

function openEdit() {
  const profile = store.user?.profile || {}
  Object.assign(form, {
    name: store.user?.name || '',
    bio: store.user?.bio || '',
    avatar: store.user?.avatar || '',
    travel_types: [...(profile.travel_types || [])],
    interests: [...(profile.interests || [])],
    pace: profile.pace || '适中',
    budget: profile.budget || '适中',
  })
  editVisible.value = true
}

async function save() {
  if (form.name.trim().length < 2) {
    ElMessage.warning('姓名至少 2 个字符')
    return
  }
  saving.value = true
  try {
    await store.updateProfile({ ...form })
    editVisible.value = false
    ElMessage.success('旅行档案已更新')
    await load()
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="page">
    <template v-if="store.user">
      <div class="page-head">
        <div>
          <h1>个人主页</h1>
          <p>完善旅行档案，让匹配更准确；出行结束后，队友的匿名评价会累计到这里。</p>
        </div>
        <el-button type="primary" size="large" @click="openEdit">编辑旅行档案</el-button>
      </div>

      <div class="profile-hero">
        <div class="profile-side">
          <PersonalityCard :user="store.user" />

          <div class="panel panel-pad profile-card">
            <div class="profile-top">
              <UserAvatar :user="store.user" :size="64" />
              <div>
                <h2>{{ store.user.name }}</h2>
                <div class="muted" style="font-size: 12px; margin-top: 4px">
                  城院学生 · 学号 {{ store.user.student_no }} · 已认证
                </div>
              </div>
            </div>
            <p class="bio">{{ store.user.bio || '还没有写个人简介，点击编辑旅行档案补充吧。' }}</p>
            <div class="tag-list">
              <span v-for="tag in [...(store.user.profile?.travel_types || []), ...(store.user.profile?.interests || [])]" :key="tag" class="tag">
                {{ tag }}
              </span>
              <span v-if="!store.user.profile?.travel_types?.length && !store.user.profile?.interests?.length" class="muted" style="font-size: 12px">
                还没有旅行标签
              </span>
            </div>
          </div>

          <div class="panel panel-pad">
            <div class="mini-label" style="margin-bottom: 8px">旅行偏好</div>
            <div class="info-row"><span>出行节奏</span><b>{{ store.user.profile?.pace || '未设置' }}</b></div>
            <div class="info-row"><span>预算档位</span><b>{{ store.user.profile?.budget || '未设置' }}</b></div>
            <div class="info-row"><span>加入时间</span><b>{{ (store.user.created_at || '').slice(0, 10) || '近期' }}</b></div>
          </div>
        </div>

        <div class="profile-main">
          <div class="panel panel-pad">
            <div class="reputation-head">
              <div>
                <div class="mini-label">旅行信誉</div>
                <div class="reputation-score">{{ publicProfile?.reputation?.score ?? store.user.reputation?.score }}</div>
                <span class="pill">{{ publicProfile?.reputation?.level || store.user.reputation?.level }}</span>
              </div>
              <div class="stat-grid" style="flex: 1; max-width: 280px">
                <div class="stat">
                  <b>{{ publicProfile?.teams_count ?? store.user.stats?.teams }}</b>
                  <small>参与小队</small>
                </div>
                <div class="stat">
                  <b>{{ store.user.stats?.posts }}</b>
                  <small>发布内容</small>
                </div>
                <div class="stat">
                  <b>{{ publicProfile?.reputation?.count ?? store.user.stats?.reviews }}</b>
                  <small>收到评价</small>
                </div>
              </div>
            </div>
            <p class="muted" style="font-size: 12px; line-height: 1.7; margin-top: 14px">
              信誉由出行后队友的匿名评价累积计算，多次被标记“临时放鸽子”等负向标签会影响后续匹配权重。
            </p>
          </div>

          <div class="panel panel-pad" style="margin-top: 18px">
            <div class="section-head">
              <h3 style="font-size: 16px">收到的评价</h3>
              <span class="muted" style="font-size: 12px">共 {{ publicProfile?.reviews?.length || 0 }} 条</span>
            </div>
            <div v-if="!publicProfile?.reviews?.length" class="empty" style="padding: 30px 0">
              还没有收到评价，和队友完成一次出行后就会出现在这里。
            </div>
            <div v-for="review in publicProfile?.reviews || []" :key="review.id" class="review-item">
              <div class="review-head">
                <span class="pill" :class="review.positive ? '' : 'amber'">{{ review.positive ? '正向评价' : '负向评价' }}</span>
                <span>{{ publicProfile?.name }} 收到匿名队友评价</span>
              </div>
              <div class="review-body">{{ review.comment || '这位队友没有填写文字评价。' }}</div>
              <div class="tag-list" style="margin-top: 8px">
                <span v-for="tag in review.tags" :key="tag" class="tag">{{ tag }}</span>
              </div>
            </div>
          </div>

          <div class="panel panel-pad" style="margin-top: 18px">
            <div class="section-head">
              <h3 style="font-size: 16px">我的小队</h3>
              <router-link to="/teams" class="muted" style="font-size: 12px">全部小队 →</router-link>
            </div>
            <div v-if="!teams.length" class="empty" style="padding: 20px 0">还没有加入小队。</div>
            <div v-for="team in teams.slice(0, 4)" :key="team.id" class="team-line" @click="router.push(`/teams/${team.id}`)">
              <span class="pill" :class="{ amber: team.status === 'finished' }">{{ team.status === 'finished' ? '已结束' : '进行中' }}</span>
              <span class="team-line-name">{{ team.name }}</span>
              <span class="muted" style="font-size: 12px">{{ team.member_count }} 人 →</span>
            </div>
          </div>
        </div>
      </div>

      <el-dialog v-model="editVisible" title="编辑旅行档案" width="560px">
        <el-form label-position="top">
          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px">
            <el-form-item label="姓名">
              <el-input v-model="form.name" />
            </el-form-item>
            <el-form-item label="头像图片链接（可选）">
              <el-input v-model="form.avatar" placeholder="https://..." />
            </el-form-item>
          </div>
          <el-form-item label="个人简介">
            <el-input v-model="form.bio" type="textarea" :rows="3" maxlength="300" show-word-limit
              placeholder="介绍一下你的旅行风格、常去的地方、想找什么样的旅伴。" />
          </el-form-item>
          <el-form-item label="出行偏好">
            <el-select v-model="form.travel_types" multiple filterable allow-create default-first-option style="width: 100%">
              <el-option v-for="item in travelOptions" :key="item" :label="item" :value="item" />
            </el-select>
          </el-form-item>
          <el-form-item label="兴趣标签">
            <el-select v-model="form.interests" multiple filterable allow-create default-first-option style="width: 100%">
              <el-option v-for="item in interestOptions" :key="item" :label="item" :value="item" />
            </el-select>
          </el-form-item>
          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px">
            <el-form-item label="出行节奏">
              <el-select v-model="form.pace" style="width: 100%">
                <el-option label="悠闲" value="悠闲" />
                <el-option label="适中" value="适中" />
                <el-option label="紧凑" value="紧凑" />
              </el-select>
            </el-form-item>
            <el-form-item label="预算档位">
              <el-select v-model="form.budget" style="width: 100%">
                <el-option label="经济" value="经济" />
                <el-option label="适中" value="适中" />
                <el-option label="品质" value="品质" />
              </el-select>
            </el-form-item>
          </div>
        </el-form>
        <template #footer>
          <el-button @click="editVisible = false">取消</el-button>
          <el-button type="primary" :loading="saving" @click="save">保存</el-button>
        </template>
      </el-dialog>
    </template>
  </div>
</template>

<style scoped>
.profile-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.profile-top {
  display: flex;
  align-items: center;
  gap: 14px;
}

.profile-top h2 {
  font-size: 20px;
}

.bio {
  font-size: 13px;
  color: var(--ink-soft);
  line-height: 1.8;
}

.reputation-head {
  display: flex;
  align-items: center;
  gap: 26px;
  flex-wrap: wrap;
}

.reputation-score {
  font-size: 42px;
  color: var(--teal);
  line-height: 1.1;
  margin: 6px 0;
}

.profile-main {
  min-width: 0;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.team-line {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px dashed var(--line);
  cursor: pointer;
  font-size: 13px;
}

.team-line:last-child {
  border-bottom: none;
}

.team-line-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
