<script setup>
import { computed } from 'vue'

const props = defineProps({ user: { type: Object, required: true } })

const tags = computed(() => {
  const profile = props.user.profile || {}
  return [...(profile.travel_types || []), ...(profile.interests || [])].slice(0, 4)
})
</script>

<template>
  <div class="personality-card">
    <div>
      <div class="label">旅行人格 · TRAVEL PERSONA</div>
      <h2>{{ user.personality?.title || '同频漫游者' }}</h2>
      <p>{{ user.personality?.slogan || '先遇见同频的人，再一起出发' }}</p>
    </div>
    <div class="personality-tags">
      <span v-for="tag in tags" :key="tag">{{ tag }}</span>
      <span v-if="!tags.length">待完善旅行标签</span>
    </div>
  </div>
</template>
