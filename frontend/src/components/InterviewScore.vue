<template>
  <div class="interview-score" :aria-label="`${score} 分，满分 10 分`">
    <el-rate :model-value="score" :max="10" disabled />
    <span class="score-number">{{ score }} / 10</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'
const props = defineProps({ score: { type: Number, required: true } })
const score = computed(() => Math.max(1, Math.min(10, Math.round(Number(props.score) || 1))))
</script>

<style scoped>
.interview-score { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
.score-number { font-weight: 600; color: #1e3552; white-space: nowrap; }
</style>
