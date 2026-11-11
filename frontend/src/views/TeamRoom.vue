<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Calendar,
  ChatDotRound,
  CircleCheck,
  Histogram,
  List,
  Picture,
  Star,
  Wallet,
} from '@element-plus/icons-vue'
import api from '../api'
import { useUserStore } from '../stores/user'
import UserAvatar from '../components/UserAvatar.vue'

const route = useRoute()
const router = useRouter()
const store = useUserStore()
const teamId = Number(route.params.id)

const data = ref(null)
const loading = ref(true)
const activeTab = ref('chat')

const tabs = [
  { key: 'chat', label: '小队聊天', icon: ChatDotRound },
  { key: 'itinerary', label: '共同行程', icon: Calendar },
  { key: 'expense', label: 'AA 记账', icon: Wallet },
  { key: 'checklist', label: '出行清单', icon: List },
  { key: 'photo', label: '共享相册', icon: Picture },
  { key: 'poll', label: '景点投票', icon: Histogram },
  { key: 'review', label: '队友互评', icon: Star },
]

const messages = ref([])
const newMessage = ref('')
const wsStatus = ref('offline')
const chatListRef = ref(null)
let ws = null
let reconnectTimer = null
let pollTimer = null
let closedByMe = false

const memberMap = computed(() =>
  Object.fromEntries((data.value?.members || []).map((member) => [member.id, member])),
)
const myId = computed(() => store.user?.id)

const itineraryGroups = computed(() => {
  const groups = {}
  for (const item of data.value?.itinerary || []) {
    if (!groups[item.day]) groups[item.day] = []
    groups[item.day].push(item)
  }
  return Object.keys(groups)
    .map(Number)
    .sort((a, b) => a - b)
    .map((day) => ({ day, items: groups[day] }))
})

async function loadTeam() {
  data.value = await api.get(`/teams/${teamId}`)
  if (!messages.value.length) messages.value = data.value.messages
  loading.value = false
}

function scrollBottom() {
  nextTick(() => {
    const el = chatListRef.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

function pushMessage(message) {
  if (!messages.value.some((item) => item.id === message.id)) {
    messages.value.push(message)
    scrollBottom()
  }
}

function connectWs() {
  if (closedByMe) return
  const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
  ws = new WebSocket(
    `${protocol}://${window.location.host}/api/ws/teams/${teamId}?token=${encodeURIComponent(store.token)}`,
  )
  ws.onopen = () => {
    wsStatus.value = 'online'
    stopPolling()
  }
  ws.onmessage = (event) => {
    try {
      const payload = JSON.parse(event.data)
      if (payload.type === 'message') pushMessage(payload.data)
    } catch {
      /* ignore */
    }
  }
  ws.onclose = () => {
    wsStatus.value = 'offline'
    startPolling()
    if (!closedByMe) reconnectTimer = setTimeout(connectWs, 5000)
  }
  ws.onerror = () => {
    wsStatus.value = 'offline'
  }
}

function startPolling() {
  if (pollTimer) return
  pollTimer = setInterval(async () => {
    if (wsStatus.value === 'online') return
    try {
      const lastId = messages.value[messages.value.length - 1]?.id || 0
      const res = await api.get(`/teams/${teamId}/messages`, { params: { after_id: lastId } })
      res.items.forEach(pushMessage)
    } catch {
      /* ignore */
    }
  }, 4000)
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

async function sendMessage() {
  const content = newMessage.value.trim()
  if (!content) return
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ content }))
    newMessage.value = ''
  } else {
    try {
      const message = await api.post(`/teams/${teamId}/messages`, { content })
      pushMessage(message)
      newMessage.value = ''
    } catch {
      /* handled globally */
    }
  }
}

/* ---------------- itinerary ---------------- */
const itineraryVisible = ref(false)
const itineraryForm = reactive({ day: 1, time: '09:00', title: '', note: '' })

function openItinerary() {
  Object.assign(itineraryForm, { day: 1, time: '09:00', title: '', note: '' })
  itineraryVisible.value = true
}

async function addItinerary() {
  if (!itineraryForm.title.trim()) {
    ElMessage.warning('请填写行程标题')
    return
  }
  await api.post(`/teams/${teamId}/itinerary`, itineraryForm)
  itineraryVisible.value = false
  ElMessage.success('已添加行程')
  await loadTeam()
}

async function deleteItinerary(item) {
  await ElMessageBox.confirm('确定删除这条行程吗？', '删除行程', { type: 'warning' })
  await api.delete(`/teams/${teamId}/itinerary/${item.id}`)
  ElMessage.success('已删除')
  await loadTeam()
}

/* ---------------- expense ---------------- */
const expenseVisible = ref(false)
const expenseForm = reactive({ description: '', amount: 0, participants: [] })

function openExpense() {
  Object.assign(expenseForm, {
    description: '',
    amount: 0,
    participants: (data.value?.members || []).map((m) => m.id),
  })
  expenseVisible.value = true
}

async function addExpense() {
  if (!expenseForm.description.trim() || expenseForm.amount <= 0) {
    ElMessage.warning('请填写支出说明和金额')
    return
  }
  await api.post(`/teams/${teamId}/expenses`, expenseForm)
  expenseVisible.value = false
  ElMessage.success('已记录支出')
  await loadTeam()
}

async function deleteExpense(expense) {
  await ElMessageBox.confirm('确定删除这条支出记录吗？', '删除支出', { type: 'warning' })
  await api.delete(`/teams/${teamId}/expenses/${expense.id}`)
  ElMessage.success('已删除')
  await loadTeam()
}

function participantNames(ids) {
  return (ids || []).map((id) => memberMap.value[id]?.name || `用户${id}`).join('、')
}

/* ---------------- checklist ---------------- */
const newChecklist = ref('')

async function addChecklist() {
  const text = newChecklist.value.trim()
  if (!text) return
  await api.post(`/teams/${teamId}/checklist`, { text })
  newChecklist.value = ''
  await loadTeam()
}

async function toggleChecklist(item) {
  await api.patch(`/teams/${teamId}/checklist/${item.id}`, { done: item.done })
}

async function deleteChecklist(item) {
  await api.delete(`/teams/${teamId}/checklist/${item.id}`)
  await loadTeam()
}

/* ---------------- photos ---------------- */
const photoCaption = ref('')
const uploading = ref(false)

async function uploadPhoto(options) {
  const formData = new FormData()
  formData.append('file', options.file)
  formData.append('caption', photoCaption.value)
  uploading.value = true
  try {
    await api.post(`/teams/${teamId}/photos`, formData)
    ElMessage.success('照片已上传')
    photoCaption.value = ''
    await loadTeam()
  } finally {
    uploading.value = false
  }
}

async function deletePhoto(photo) {
  await ElMessageBox.confirm('确定删除这张照片吗？', '删除照片', { type: 'warning' })
  await api.delete(`/teams/${teamId}/photos/${photo.id}`)
  await loadTeam()
}

/* ---------------- polls ---------------- */
const pollVisible = ref(false)
const pollForm = reactive({ question: '', options: ['', ''] })

function openPoll() {
  Object.assign(pollForm, { question: '', options: ['', ''] })
  pollVisible.value = true
}

function addPollOption() {
  if (pollForm.options.length < 8) pollForm.options.push('')
}

function removePollOption(index) {
  if (pollForm.options.length > 2) pollForm.options.splice(index, 1)
}

async function createPoll() {
  const options = pollForm.options.map((item) => item.trim()).filter(Boolean)
  if (!pollForm.question.trim() || options.length < 2) {
    ElMessage.warning('请填写问题并至少保留两个选项')
    return
  }
  await api.post(`/teams/${teamId}/polls`, { question: pollForm.question, options })
  pollVisible.value = false
  ElMessage.success('投票已创建')
  await loadTeam()
}

async function vote(poll, index) {
  await api.post(`/teams/${teamId}/polls/${poll.id}/vote`, { option_index: index })
  await loadTeam()
}

function pollPercent(poll, index) {
  if (!poll.total_votes) return 0
  return Math.round((poll.counts[index] / poll.total_votes) * 100)
}

/* ---------------- reviews ---------------- */
const reviewVisible = ref(false)
const reviewTarget = ref(null)
const reviewForm = reactive({ positive: true, tags: [], comment: '' })

const positiveTags = ['行程规划清晰', '靠谱队友', '拍照好看', '情绪稳定', '装备齐全', '时间观念强', '沟通顺畅']
const negativeTags = ['临时放鸽子', '沟通不畅', '行程混乱', '费用不清', '迟到']

const reviewTagOptions = computed(() => (reviewForm.positive ? positiveTags : negativeTags))

function openReview(member) {
  reviewTarget.value = member
  Object.assign(reviewForm, { positive: true, tags: [], comment: '' })
  reviewVisible.value = true
}

async function submitReview() {
  if (!reviewTarget.value) return
  await api.post(`/teams/${teamId}/reviews`, {
    target_id: reviewTarget.value.id,
    positive: reviewForm.positive,
    tags: reviewForm.tags,
    comment: reviewForm.comment,
  })
  reviewVisible.value = false
  ElMessage.success('评价已提交，将以匿名方式展示')
  await loadTeam()
}

function isReviewed(memberId) {
  return (data.value?.my_reviewed || []).includes(memberId)
}

async function finishTeam() {
  await ElMessageBox.confirm('结束后小队将进入互评阶段，聊天和资料仍可查看。确定结束行程吗？', '结束行程', {
    type: 'warning',
    confirmButtonText: '结束行程',
    cancelButtonText: '再看看',
  })
  const res = await api.post(`/teams/${teamId}/finish`)
  ElMessage.success(res.message)
  await loadTeam()
}

onMounted(async () => {
  try {
    await loadTeam()
    connectWs()
    startPolling()
    scrollBottom()
  } catch {
    loading.value = false
  }
})

onBeforeUnmount(() => {
  closedByMe = true
  if (reconnectTimer) clearTimeout(reconnectTimer)
  stopPolling()
  if (ws) ws.close()
})
</script>

<template>
  <div v-loading="loading" class="page">
    <template v-if="data">
      <el-button link @click="router.push('/teams')" style="margin-bottom: 12px">
        <el-icon><ArrowLeft /></el-icon> 返回我的小队
      </el-button>

      <div class="panel team-head">
        <div>
          <div style="display: flex; gap: 8px; align-items: center">
            <span class="pill" :class="{ amber: data.team.status === 'finished' }">
              {{ data.team.status === 'finished' ? '行程已结束' : '进行中' }}
            </span>
            <span class="pill gray">{{ data.team.destination }}</span>
          </div>
          <h1 style="margin-top: 10px">{{ data.team.name }}</h1>
          <div class="meta">
            <span v-if="data.team.start_date"><el-icon><Calendar /></el-icon> {{ data.team.start_date }} 出发</span>
            <span>{{ data.team.days }} 天</span>
            <span>人均预算 ¥{{ data.team.budget }}</span>
            <span>{{ data.members.length }} 位队员</span>
          </div>
        </div>
        <div class="team-head-actions">
          <div class="avatar-row">
            <UserAvatar v-for="member in data.members" :key="member.id" :user="member" :size="34" />
          </div>
          <el-button v-if="data.team.is_leader && data.team.status !== 'finished'" @click="finishTeam">
            结束行程
          </el-button>
          <el-button @click="router.push(`/posts/${data.team.post_id}`)">查看招募帖</el-button>
        </div>
      </div>

      <div class="team-tabs">
        <aside class="tab-rail">
          <button
            v-for="tab in tabs"
            :key="tab.key"
            class="tab-btn"
            :class="{ active: activeTab === tab.key }"
            @click="activeTab = tab.key"
          >
            <el-icon><component :is="tab.icon" /></el-icon>
            {{ tab.label }}
          </button>
          <div class="divider"></div>
          <div class="mini-label" style="padding: 0 8px 8px">小队成员</div>
          <div style="display: flex; flex-direction: column; gap: 8px; padding: 0 8px 8px">
            <div v-for="member in data.members" :key="member.id" class="author-line" style="cursor: pointer" @click="router.push(`/users/${member.id}`)">
              <UserAvatar :user="member" :size="28" />
              <div style="display: flex; flex-direction: column">
                <span style="font-size: 13px">{{ member.name }}</span>
                <span class="muted" style="font-size: 10px">{{ member.personality?.title }}</span>
              </div>
            </div>
          </div>
        </aside>

        <section class="tab-content">
          <!-- 聊天 -->
          <div v-if="activeTab === 'chat'" class="chat-box">
            <div class="chat-head">
              <span>小队聊天 · 仅队员可见</span>
              <span v-if="wsStatus === 'online'" class="pill">实时在线</span>
              <span v-else class="chat-tip">实时连接断开，已切换为轮询</span>
            </div>
            <div ref="chatListRef" class="chat-list">
              <div v-if="!messages.length" class="empty">还没有消息，先打个招呼吧。</div>
              <div v-for="message in messages" :key="message.id" class="chat-line" :class="{ mine: message.user?.id === myId }">
                <UserAvatar :user="message.user" :size="34" />
                <div class="chat-bubble-wrap">
                  <span class="chat-name">{{ message.user?.name }} · {{ message.created_at?.slice(11, 16) }}</span>
                  <div class="chat-bubble">{{ message.content }}</div>
                </div>
              </div>
            </div>
            <div class="chat-input">
              <el-input
                v-model="newMessage"
                placeholder="说点什么，回车发送"
                maxlength="500"
                @keyup.enter="sendMessage"
              />
              <el-button type="primary" @click="sendMessage">发送</el-button>
            </div>
          </div>

          <!-- 行程 -->
          <div v-else-if="activeTab === 'itinerary'" class="room-panel">
            <div class="head">
              <div>
                <h3>共同行程看板</h3>
                <p class="muted" style="font-size: 12px; margin-top: 4px">队员都可以添加和调整行程，重要安排建议写清时间与集合点。</p>
              </div>
              <el-button type="primary" @click="openItinerary">
                <el-icon style="margin-right: 4px"><Plus /></el-icon>添加行程
              </el-button>
            </div>

            <div v-if="!data.itinerary.length" class="empty">还没有行程安排，先添加第一天的计划吧。</div>
            <div v-for="group in itineraryGroups" :key="group.day" class="day-group">
              <div class="day-badge">DAY {{ group.day }}</div>
              <div class="timeline">
                <div v-for="item in group.items" :key="item.id" class="timeline-item">
                  <div class="time">{{ item.time || '--:--' }}</div>
                  <div class="dot"></div>
                  <div class="timeline-body">
                    <b>{{ item.title }}</b>
                    <p v-if="item.note">{{ item.note }}</p>
                    <small class="muted">{{ item.creator }} 添加</small>
                  </div>
                  <el-button
                    v-if="item.creator === store.user.name || data.team.is_leader"
                    link
                    type="danger"
                    size="small"
                    @click="deleteItinerary(item)"
                  >
                    删除
                  </el-button>
                </div>
              </div>
            </div>
          </div>

          <!-- 记账 -->
          <div v-else-if="activeTab === 'expense'" class="room-panel">
            <div class="head">
              <div>
                <h3>AA 自动记账</h3>
                <p class="muted" style="font-size: 12px; margin-top: 4px">记录支出并选择分摊成员，系统自动计算谁该补给谁。</p>
              </div>
              <el-button type="primary" @click="openExpense">记录支出</el-button>
            </div>

            <div class="expense-summary">
              <div>
                <div class="mini-label">小队总支出</div>
                <div class="expense-total">¥{{ data.total_expense }}</div>
              </div>
              <div class="settle-box">
                <div class="mini-label" style="margin-bottom: 6px">结算建议</div>
                <div v-if="!data.settlement.length" class="muted" style="font-size: 13px">账目已平衡，无需转账。</div>
                <div v-for="(row, index) in data.settlement" :key="index" class="settle-row">
                  <span>{{ row.from }}</span>
                  <el-icon><Right /></el-icon>
                  <span>{{ row.to }}</span>
                  <span class="settle-amount">¥{{ row.amount }}</span>
                </div>
              </div>
            </div>

            <el-table :data="data.expenses" style="width: 100%; margin-top: 18px">
              <el-table-column prop="description" label="支出说明" min-width="140" />
              <el-table-column prop="payer_name" label="付款人" width="90" />
              <el-table-column label="金额" width="100">
                <template #default="{ row }">¥{{ row.amount }}</template>
              </el-table-column>
              <el-table-column label="分摊成员" min-width="170">
                <template #default="{ row }">
                  <span class="muted" style="font-size: 12px">{{ participantNames(row.participants) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="" width="70">
                <template #default="{ row }">
                  <el-button
                    v-if="row.payer_id === myId || data.team.is_leader"
                    link
                    type="danger"
                    size="small"
                    @click="deleteExpense(row)"
                  >
                    删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
            <div v-if="!data.expenses.length" class="empty">还没有支出记录。</div>
          </div>

          <!-- 清单 -->
          <div v-else-if="activeTab === 'checklist'" class="room-panel">
            <div class="head">
              <div>
                <h3>出行物品清单</h3>
                <p class="muted" style="font-size: 12px; margin-top: 4px">出发前一起勾选，避免有人重复带、有人忘带。</p>
              </div>
            </div>
            <div class="checklist-input">
              <el-input v-model="newChecklist" placeholder="添加物品，例如：充电宝、雨衣、登山杖" @keyup.enter="addChecklist" />
              <el-button type="primary" @click="addChecklist">添加</el-button>
            </div>
            <div class="checklist">
              <div v-for="item in data.checklist" :key="item.id" class="check-row" :class="{ done: item.done }">
                <el-checkbox v-model="item.done" @change="toggleChecklist(item)" />
                <span class="check-text">{{ item.text }}</span>
                <span class="muted" style="font-size: 11px">{{ item.creator }}</span>
                <el-button link type="danger" size="small" @click="deleteChecklist(item)">删除</el-button>
              </div>
              <div v-if="!data.checklist.length" class="empty">清单还是空的，先加上最重要的装备吧。</div>
            </div>
          </div>

          <!-- 相册 -->
          <div v-else-if="activeTab === 'photo'" class="room-panel">
            <div class="head">
              <div>
                <h3>队员共享相册</h3>
                <p class="muted" style="font-size: 12px; margin-top: 4px">仅小队成员可见，支持 jpg / png / webp，单张不超过 5MB。</p>
              </div>
              <div style="display: flex; gap: 8px; align-items: center">
                <el-input v-model="photoCaption" placeholder="照片说明（可选）" style="width: 170px" />
                <el-upload :show-file-list="false" :http-request="uploadPhoto" accept="image/*">
                  <el-button type="primary" :loading="uploading">上传照片</el-button>
                </el-upload>
              </div>
            </div>
            <div v-if="!data.photos.length" class="empty">相册还是空的，上传第一张旅途照片吧。</div>
            <div v-else class="photo-grid">
              <div v-for="photo in data.photos" :key="photo.id" class="photo-item">
                <el-image
                  :src="photo.url"
                  :preview-src-list="[photo.url]"
                  fit="cover"
                  style="width: 100%; height: 150px; display: block"
                  preview-teleported
                />
                <div class="caption">
                  <span>{{ photo.caption || '旅途瞬间' }} · {{ photo.uploader }}</span>
                  <el-button
                    v-if="photo.uploader === store.user.name || data.team.is_leader"
                    link
                    type="danger"
                    size="small"
                    @click="deletePhoto(photo)"
                  >
                    删除
                  </el-button>
                </div>
              </div>
            </div>
          </div>

          <!-- 投票 -->
          <div v-else-if="activeTab === 'poll'" class="room-panel">
            <div class="head">
              <div>
                <h3>景点与安排投票</h3>
                <p class="muted" style="font-size: 12px; margin-top: 4px">意见不一致时，用投票快速达成共识。</p>
              </div>
              <el-button type="primary" @click="openPoll">发起投票</el-button>
            </div>
            <div v-if="!data.polls.length" class="empty">还没有投票，遇到分歧时发起一个吧。</div>
            <div v-for="poll in data.polls" :key="poll.id" class="poll-card">
              <div class="poll-question">
                <b>{{ poll.question }}</b>
                <span class="muted" style="font-size: 12px">{{ poll.total_votes }} 人已投</span>
              </div>
              <div v-for="(option, index) in poll.options" :key="index" class="poll-option">
                <div class="poll-label">
                  <span>{{ option }}</span>
                  <span>{{ poll.counts[index] }} 票 · {{ pollPercent(poll, index) }}%</span>
                </div>
                <el-progress :percentage="pollPercent(poll, index)" :show-text="false" :stroke-width="8" />
                <div class="vote-option">
                  <el-radio :model-value="poll.my_vote" :value="index" :disabled="poll.my_vote !== null" @change="vote(poll, index)">
                    投票 / 改票
                  </el-radio>
                </div>
              </div>
            </div>
          </div>

          <!-- 评价 -->
          <div v-else class="room-panel">
            <div class="head">
              <div>
                <h3>队友匿名互评</h3>
                <p class="muted" style="font-size: 12px; margin-top: 4px">
                  评价以匿名方式累计到个人信誉，多条评价共同计算，降低恶意刷分影响。
                </p>
              </div>
              <span v-if="data.team.status !== 'finished'" class="pill gray">结束行程后开放</span>
            </div>

            <div class="review-members">
              <div v-for="member in data.members.filter((m) => m.id !== myId)" :key="member.id" class="review-member">
                <UserAvatar :user="member" :size="40" />
                <div style="flex: 1">
                  <div style="font-size: 14px">{{ member.name }}</div>
                  <div class="muted" style="font-size: 11px">信誉 {{ member.reputation?.score }} · {{ member.reputation?.level }}</div>
                </div>
                <span v-if="isReviewed(member.id)" class="pill">已评价</span>
                <el-button
                  v-else
                  size="small"
                  type="primary"
                  :disabled="data.team.status !== 'finished'"
                  @click="openReview(member)"
                >
                  评价队友
                </el-button>
              </div>
            </div>

            <div class="divider"></div>
            <div class="mini-label">匿名评价记录</div>
            <div v-if="!data.reviews.length" class="empty" style="padding: 26px 0">还没有评价记录。</div>
            <div v-for="review in data.reviews" :key="review.id" class="review-item">
              <div class="review-head">
                <span class="pill" :class="review.positive ? '' : 'amber'">{{ review.positive ? '正向评价' : '负向评价' }}</span>
                <span>{{ review.target_name }}</span>
                <span class="muted" style="font-size: 11px">来自匿名队友</span>
              </div>
              <div class="review-body">{{ review.comment || '这位队友没有填写文字评价。' }}</div>
              <div class="tag-list" style="margin-top: 8px">
                <span v-for="tag in review.tags" :key="tag" class="tag">{{ tag }}</span>
              </div>
            </div>
          </div>
        </section>
      </div>

      <!-- 行程弹窗 -->
      <el-dialog v-model="itineraryVisible" title="添加行程" width="480px">
        <el-form label-position="top">
          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px">
            <el-form-item label="第几天">
              <el-input-number v-model="itineraryForm.day" :min="1" :max="data.team.days" style="width: 100%" />
            </el-form-item>
            <el-form-item label="时间">
              <el-time-picker v-model="itineraryForm.time" format="HH:mm" value-format="HH:mm" placeholder="选择时间" style="width: 100%" />
            </el-form-item>
          </div>
          <el-form-item label="行程标题">
            <el-input v-model="itineraryForm.title" placeholder="例如：山脚集合出发" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="itineraryForm.note" type="textarea" :rows="2" placeholder="集合点、交通方式、注意事项等" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="itineraryVisible = false">取消</el-button>
          <el-button type="primary" @click="addItinerary">添加</el-button>
        </template>
      </el-dialog>

      <!-- 记账弹窗 -->
      <el-dialog v-model="expenseVisible" title="记录支出" width="500px">
        <el-form label-position="top">
          <el-form-item label="支出说明">
            <el-input v-model="expenseForm.description" placeholder="例如：往返包车 / 晚餐 / 门票" />
          </el-form-item>
          <el-form-item label="金额（元）">
            <el-input-number v-model="expenseForm.amount" :min="0" :max="100000" :precision="2" style="width: 100%" />
          </el-form-item>
          <el-form-item label="参与分摊的队员">
            <el-checkbox-group v-model="expenseForm.participants">
              <el-checkbox v-for="member in data.members" :key="member.id" :value="member.id">
                {{ member.name }}
              </el-checkbox>
            </el-checkbox-group>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="expenseVisible = false">取消</el-button>
          <el-button type="primary" @click="addExpense">保存</el-button>
        </template>
      </el-dialog>

      <!-- 投票弹窗 -->
      <el-dialog v-model="pollVisible" title="发起投票" width="480px">
        <el-form label-position="top">
          <el-form-item label="投票问题">
            <el-input v-model="pollForm.question" placeholder="例如：第二天上午去哪里？" />
          </el-form-item>
          <el-form-item label="选项">
            <div style="display: flex; flex-direction: column; gap: 8px; width: 100%">
              <div v-for="(_, index) in pollForm.options" :key="index" style="display: flex; gap: 8px">
                <el-input v-model="pollForm.options[index]" :placeholder="`选项 ${index + 1}`" />
                <el-button v-if="pollForm.options.length > 2" @click="removePollOption(index)">删除</el-button>
              </div>
              <el-button v-if="pollForm.options.length < 8" link type="primary" @click="addPollOption">+ 添加选项</el-button>
            </div>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="pollVisible = false">取消</el-button>
          <el-button type="primary" @click="createPoll">创建投票</el-button>
        </template>
      </el-dialog>

      <!-- 评价弹窗 -->
      <el-dialog v-model="reviewVisible" title="评价队友" width="480px">
        <p class="muted" style="font-size: 13px; margin-bottom: 14px">
          评价对象：<b style="color: var(--ink)">{{ reviewTarget?.name }}</b>。评价内容将以匿名方式记录。
        </p>
        <el-form label-position="top">
          <el-form-item label="评价倾向">
            <el-radio-group v-model="reviewForm.positive">
              <el-radio :value="true">正向评价</el-radio>
              <el-radio :value="false">负向评价</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="标签">
            <el-checkbox-group v-model="reviewForm.tags">
              <el-checkbox v-for="tag in reviewTagOptions" :key="tag" :value="tag">{{ tag }}</el-checkbox>
            </el-checkbox-group>
          </el-form-item>
          <el-form-item label="补充说明">
            <el-input v-model="reviewForm.comment" type="textarea" :rows="3" maxlength="300" show-word-limit placeholder="描述合作体验，帮助其他同学判断是否适合结伴。" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="reviewVisible = false">取消</el-button>
          <el-button type="primary" @click="submitReview">提交评价</el-button>
        </template>
      </el-dialog>
    </template>
  </div>
</template>

<style scoped>
.day-group {
  margin-bottom: 24px;
}

.day-badge {
  display: inline-block;
  font-size: 11px;
  letter-spacing: 2px;
  color: var(--teal);
  background: var(--teal-soft);
  border-radius: 6px;
  padding: 4px 10px;
  margin-bottom: 12px;
}

.timeline {
  border-left: 1px dashed #cfdcd8;
  margin-left: 26px;
  padding-left: 20px;
}

.timeline-item {
  position: relative;
  display: flex;
  gap: 14px;
  padding: 10px 0;
  align-items: flex-start;
}

.timeline-item .time {
  font-size: 12px;
  color: var(--teal);
  font-weight: 600;
  width: 44px;
  flex-shrink: 0;
}

.timeline-item .dot {
  position: absolute;
  left: -25px;
  top: 16px;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--amber);
  border: 2px solid #fff;
  box-shadow: 0 0 0 1px var(--amber);
}

.timeline-body {
  flex: 1;
}

.timeline-body b {
  font-size: 14px;
}

.timeline-body p {
  font-size: 12px;
  color: var(--ink-soft);
  margin-top: 4px;
  line-height: 1.6;
}

.timeline-body small {
  font-size: 11px;
}

.expense-summary {
  display: grid;
  grid-template-columns: 200px 1fr;
  gap: 20px;
  background: var(--bg-soft);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 18px;
}

.settle-box {
  border-left: 1px dashed var(--line);
  padding-left: 20px;
}

.checklist-input {
  display: flex;
  gap: 10px;
  margin-bottom: 16px;
}

.check-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 10px;
  margin-bottom: 8px;
}

.check-row.done .check-text {
  text-decoration: line-through;
  color: var(--ink-faint);
}

.check-text {
  flex: 1;
  font-size: 14px;
}

.poll-card {
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 18px;
  margin-bottom: 16px;
  background: var(--bg-soft);
}

.poll-question {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  gap: 10px;
}

.vote-option :deep(.el-radio) {
  margin-right: 0;
}

.review-members {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.review-member {
  display: flex;
  align-items: center;
  gap: 12px;
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 12px 14px;
}

.review-item {
  padding: 14px 0;
  border-bottom: 1px dashed var(--line);
}

.review-item:last-child {
  border-bottom: none;
}

.review-head {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.review-body {
  font-size: 13px;
  margin-top: 8px;
  line-height: 1.7;
  color: var(--ink-soft);
}

@media (max-width: 680px) {
  .expense-summary,
  .review-members {
    grid-template-columns: 1fr;
  }

  .settle-box {
    border-left: none;
    border-top: 1px dashed var(--line);
    padding-left: 0;
    padding-top: 14px;
  }
}
</style>
