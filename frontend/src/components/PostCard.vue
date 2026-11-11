<script setup>
import { computed } from 'vue'
import UserAvatar from './UserAvatar.vue'

const props = defineProps({ post: { type: Object, required: true } })

const typeMap = {
  team: { label: '组队招募', cls: 'pill' },
  note: { label: '游记攻略', cls: 'pill amber' },
  chat: { label: '闲聊', cls: 'pill gray' },
}
const typeInfo = computed(() => typeMap[props.post.type] || typeMap.chat)
const isFull = computed(() => props.post.status === 'closed' || props.post.status === 'removed')
</script>

<template>
  <router-link :to="`/posts/${post.id}`" class="post-card">
    <div class="post-card-head">
      <span :class="typeInfo.cls">{{ typeInfo.label }}</span>
      <span v-if="post.status === 'closed'" class="pill gray">已停止招募</span>
      <span v-else-if="post.status === 'removed'" class="pill gray">已下架</span>
      <span v-else-if="post.start_date" class="post-meta">{{ post.start_date }} 出发</span>
    </div>
    <h3>{{ post.title }}</h3>
    <p class="excerpt">{{ post.content || '发起人还没有填写详细说明。' }}</p>
    <div v-if="post.tags?.length" class="tag-list">
      <span v-for="tag in post.tags" :key="tag" class="tag">{{ tag }}</span>
    </div>
    <div class="post-meta">
      <span v-if="post.destination"><el-icon><Location /></el-icon>{{ post.destination }}</span>
      <span v-if="post.type === 'team'"><el-icon><Timer /></el-icon>{{ post.days }} 天</span>
      <span v-if="post.type === 'team'"><el-icon><Wallet /></el-icon>人均 ¥{{ post.budget }}</span>
      <span v-if="post.type === 'team'">
        <el-icon><User /></el-icon>{{ post.member_count }}/{{ post.max_members }} 人
      </span>
    </div>
    <div class="post-card-foot">
      <div class="author-line">
        <UserAvatar :user="post.author" :size="26" />
        <span>{{ post.author?.name }}</span>
        <span class="muted">· {{ post.author?.personality?.title }}</span>
      </div>
      <span class="muted" style="font-size: 12px">查看详情 →</span>
    </div>
  </router-link>
</template>
