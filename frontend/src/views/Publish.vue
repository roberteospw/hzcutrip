<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

const route = useRoute()
const router = useRouter()
const formRef = ref(null)
const submitting = ref(false)
const partnerName = computed(() => route.query.name || '')

const types = [
  { value: 'team', label: '组队招募', desc: '发布出行计划，等待同频的人申请加入' },
  { value: 'note', label: '游记攻略', desc: '分享路线、攻略与旅途故事' },
  { value: 'chat', label: '闲聊', desc: '随便聊聊旅行相关的话题' },
]
const circles = ['山野户外', '城市漫游', '海岛度假', '美食探店', '摄影旅行', '闲聊']
const tagOptions = ['徒步', '露营', '骑行', '摄影', '美食', '日出', '海岛', '潜水', 'City Walk', '音乐', '演出', '自驾']

const form = reactive({
  type: 'team',
  title: partnerName.value ? `和${partnerName.value}一起出发的结伴计划` : '',
  content: partnerName.value ? `希望能和${partnerName.value}一起出发，欢迎其他同频同学一起加入。` : '',
  destination: '',
  start_date: '',
  days: 2,
  budget: 500,
  tags: [],
  circle: '山野户外',
  max_members: 4,
})

const rules = {
  title: [{ required: true, message: '请填写标题', trigger: 'blur' }],
  destination: [{ required: true, message: '组队帖需要填写目的地', trigger: 'blur' }],
}

async function submit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  submitting.value = true
  try {
    const data = await api.post('/posts', {
      type: form.type,
      title: form.title,
      content: form.content,
      destination: form.type === 'team' ? form.destination : form.destination,
      start_date: form.start_date || '',
      days: form.days,
      budget: form.budget,
      tags: form.tags,
      circle: form.circle,
      max_members: form.max_members,
    })
    ElMessage.success('发布成功')
    if (form.type === 'team' && data.team_id) {
      router.push(`/teams/${data.team_id}`)
    } else {
      router.push(`/posts/${data.id}`)
    }
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="page-narrow">
    <div class="page-head">
      <div>
        <h1>发布内容</h1>
        <p>把计划说清楚，会更容易遇到同频的人。</p>
      </div>
    </div>

    <el-alert
      v-if="partnerName"
      type="warning"
      :closable="false"
      show-icon
      :title="`已记录意向旅伴：${partnerName}。发布后对方可在圈子广场看到你的计划。`"
      style="margin-bottom: 18px"
    />

    <div class="panel panel-pad">
      <div class="type-picker">
        <button
          v-for="item in types"
          :key="item.value"
          class="type-option"
          :class="{ active: form.type === item.value }"
          @click="form.type = item.value"
        >
          <b>{{ item.label }}</b>
          <small>{{ item.desc }}</small>
        </button>
      </div>

      <el-form ref="formRef" :model="form" :rules="form.type === 'team' ? rules : { title: rules.title }" label-position="top" style="margin-top: 24px">
        <el-form-item label="标题" prop="title">
          <el-input v-model="form.title" maxlength="60" show-word-limit placeholder="例如：周末去四明山看云海，缺 2 位旅伴" size="large" />
        </el-form-item>

        <el-form-item label="正文">
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="5"
            maxlength="1200"
            show-word-limit
            placeholder="介绍一下行程安排、对队友的期待、费用分摊方式等"
          />
        </el-form-item>

        <div class="form-grid">
          <el-form-item :label="form.type === 'team' ? '目的地' : '地点'" :prop="form.type === 'team' ? 'destination' : ''">
            <el-input v-model="form.destination" placeholder="例如：四明山 / 西湖" />
          </el-form-item>
          <el-form-item label="所属圈子">
            <el-select v-model="form.circle" style="width: 100%">
              <el-option v-for="circle in circles" :key="circle" :label="circle" :value="circle" />
            </el-select>
          </el-form-item>
        </div>

        <template v-if="form.type === 'team'">
          <div class="form-grid">
            <el-form-item label="出发日期">
              <el-date-picker v-model="form.start_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%" />
            </el-form-item>
            <el-form-item label="行程天数">
              <el-input-number v-model="form.days" :min="1" :max="30" style="width: 100%" />
            </el-form-item>
          </div>
          <div class="form-grid">
            <el-form-item label="人均预算（元）">
              <el-input-number v-model="form.budget" :min="0" :max="20000" :step="50" style="width: 100%" />
            </el-form-item>
            <el-form-item label="队伍人数上限">
              <el-input-number v-model="form.max_members" :min="2" :max="10" style="width: 100%" />
            </el-form-item>
          </div>
        </template>

        <el-form-item label="标签">
          <el-select v-model="form.tags" multiple filterable allow-create default-first-option placeholder="选择或输入标签，便于匹配" style="width: 100%">
            <el-option v-for="tag in tagOptions" :key="tag" :label="tag" :value="tag" />
          </el-select>
        </el-form-item>

        <div style="display: flex; justify-content: flex-end; gap: 10px; margin-top: 8px">
          <el-button @click="router.back()">取消</el-button>
          <el-button type="primary" :loading="submitting" @click="submit">发布</el-button>
        </div>
      </el-form>
    </div>
  </div>
</template>

<style scoped>
.type-picker {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.type-option {
  text-align: left;
  border: 1px solid var(--line);
  background: var(--bg-soft);
  border-radius: 12px;
  padding: 14px 16px;
  cursor: pointer;
  font-family: inherit;
  display: flex;
  flex-direction: column;
  gap: 5px;
  transition: all 0.18s ease;
}

.type-option b {
  font-size: 14px;
  color: var(--ink);
}

.type-option small {
  font-size: 11px;
  color: var(--ink-faint);
  line-height: 1.5;
}

.type-option.active {
  border-color: var(--teal);
  background: var(--teal-soft);
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

@media (max-width: 680px) {
  .type-picker,
  .form-grid {
    grid-template-columns: 1fr;
  }
}
</style>
