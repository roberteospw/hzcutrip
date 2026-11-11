<script setup>
import { computed } from 'vue'

const props = defineProps({
  user: { type: Object, default: null },
  size: { type: Number, default: 44 },
})

const palette = ['#14655f', '#c98632', '#5a6f9c', '#8a5a7a', '#4f7a52', '#8a5a3a']

const bg = computed(() => {
  const id = props.user?.id || 0
  return palette[id % palette.length]
})
const initial = computed(() => (props.user?.name || '旅').slice(0, 1))
</script>

<template>
  <div
    class="avatar"
    :style="{ width: `${size}px`, height: `${size}px`, fontSize: `${Math.round(size * 0.4)}px`, background: bg }"
  >
    <img v-if="user?.avatar" :src="user.avatar" :alt="user.name" />
    <span v-else>{{ initial }}</span>
  </div>
</template>
