<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../stores/user'

const route = useRoute()
const router = useRouter()
const store = useUserStore()

const mode = ref('login')
const loading = ref(false)
const formRef = ref(null)

const form = reactive({
  student_no: '',
  name: '',
  password: '',
  confirm: '',
  pace: '适中',
  budget: '适中',
  travel_types: [],
  interests: [],
})

const travelOptions = ['徒步', '露营', '骑行', 'City Walk', '海岛', '潜水', '自驾', '摄影']
const interestOptions = ['摄影', '美食', '音乐', '徒步', '露营', '骑行', '潜水', '日出', '探店', '演出']

const rules = computed(() => {
  const base = {
    student_no: [{ required: true, message: '请输入学号或管理员账号', trigger: 'blur' }],
    password: [
      { required: true, message: '请输入密码', trigger: 'blur' },
      { min: 6, message: '密码至少 6 位', trigger: 'blur' },
    ],
  }
  if (mode.value === 'register') {
    base.student_no = [
      { required: true, message: '请输入学号', trigger: 'blur' },
      { pattern: /^[A-Za-z0-9]{6,16}$/, message: '学号为 6-16 位字母或数字', trigger: 'blur' },
    ]
    base.name = [{ required: true, message: '请输入真实姓名', trigger: 'blur' }]
    base.confirm = [
      {
        validator: (_rule, value, callback) => {
          if (!value) callback(new Error('请再次输入密码'))
          else if (value !== form.password) callback(new Error('两次输入的密码不一致'))
          else callback()
        },
        trigger: 'blur',
      },
    ]
  }
  return base
})

function switchMode(next) {
  mode.value = next
  formRef.value?.clearValidate()
}

function fillDemo(studentNo, password) {
  form.student_no = studentNo
  form.password = password
  mode.value = 'login'
}

async function submit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    if (mode.value === 'login') {
      await store.login({ student_no: form.student_no, password: form.password })
      ElMessage.success('欢迎回来')
      router.push(route.query.redirect || '/')
    } else {
      await store.register({
        student_no: form.student_no,
        name: form.name,
        password: form.password,
        profile: {
          travel_types: form.travel_types,
          interests: form.interests,
          pace: form.pace,
          budget: form.budget,
        },
      })
      ElMessage.success('注册成功，等待管理员审核学籍')
      form.password = ''
      form.confirm = ''
      mode.value = 'login'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-shell">
    <div class="login-visual">
      <router-link to="/login" class="brand">
        <span class="brand-mark"><el-icon><Compass /></el-icon></span>
        <span class="brand-text">
          <b>城院同频旅伴</b>
          <small>CAMPUS TRAVEL COMPANION</small>
        </span>
      </router-link>
      <div>
        <h1>先遇见<span>同频的人</span><br />再一起出发</h1>
        <p>
          学号认证的城院结伴旅行社区。找到兴趣、节奏、预算都合拍的旅伴，在小队空间里完成聊天、行程、记账与复盘。
        </p>
      </div>
      <div class="footnote">G09 软件工程项目 · 校内试点版本</div>
    </div>

    <div class="login-form-side">
      <div class="login-card">
        <div class="mode-switch">
          <button :class="{ active: mode === 'login' }" @click="switchMode('login')">登录</button>
          <button :class="{ active: mode === 'register' }" @click="switchMode('register')">注册</button>
        </div>
        <h2>{{ mode === 'login' ? '欢迎回到同频旅伴' : '加入城院旅行圈' }}</h2>
        <p class="hint">
          {{ mode === 'login'
            ? '使用学号登录，继续寻找你的下一段旅程。'
            : '仅限城院在校学生注册，提交后需管理员审核学籍。' }}
        </p>

        <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent>
          <el-form-item label="学号" prop="student_no">
            <el-input v-model="form.student_no" placeholder="例如 20230001" size="large" />
          </el-form-item>
          <el-form-item v-if="mode === 'register'" label="真实姓名" prop="name">
            <el-input v-model="form.name" placeholder="用于学籍核验" size="large" />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input v-model="form.password" type="password" show-password size="large" placeholder="至少 6 位" />
          </el-form-item>
          <el-form-item v-if="mode === 'register'" label="确认密码" prop="confirm">
            <el-input v-model="form.confirm" type="password" show-password size="large" />
          </el-form-item>

          <template v-if="mode === 'register'">
            <el-form-item label="出行偏好（可多选）">
              <el-select v-model="form.travel_types" multiple filterable allow-create default-first-option
                placeholder="选择或输入出行方式" style="width: 100%">
                <el-option v-for="item in travelOptions" :key="item" :label="item" :value="item" />
              </el-select>
            </el-form-item>
            <el-form-item label="兴趣标签（可多选）">
              <el-select v-model="form.interests" multiple filterable allow-create default-first-option
                placeholder="选择或输入兴趣" style="width: 100%">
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
          </template>

          <el-button type="primary" size="large" style="width: 100%; margin-top: 8px" :loading="loading" @click="submit">
            {{ mode === 'login' ? '登录' : '提交注册' }}
          </el-button>
        </el-form>

        <div class="demo-box">
          演示账号：<br />
          <b>20230001 / 123456</b> 林小满（发起人）　<b>20230002 / 123456</b> 陈野<br />
          管理员：<b>admin / admin123</b>
          <br />
          <el-button link type="primary" size="small" @click="fillDemo('20230001', '123456')">一键填入</el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.mode-switch {
  display: inline-flex;
  padding: 4px;
  border-radius: 11px;
  background: #ece8de;
  margin-bottom: 22px;
}

.mode-switch button {
  border: none;
  background: transparent;
  padding: 7px 22px;
  border-radius: 8px;
  font-size: 13px;
  color: #6b7a78;
  cursor: pointer;
  font-family: inherit;
  transition: all 0.2s ease;
}

.mode-switch button.active {
  background: #fff;
  color: var(--teal-deep);
  font-weight: 600;
  box-shadow: 0 4px 10px -6px rgba(0, 0, 0, 0.35);
}
</style>
