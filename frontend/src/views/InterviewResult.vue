<template>
  <div v-loading="loading">
    <page-heading
      eyebrow="REFLECT AND MOVE FORWARD"
      title="你的面试复盘报告"
      description="看见已经做到的，也找到下一次可以做得更好的。"
    />
    <div v-if="result" class="report-practice-mode">
      <el-tag type="info" effect="plain">{{
        practiceModeLabel(difficultyMode, initialDifficulty)
      }}</el-tag>
    </div>
    <interview-result
      v-if="result"
      :result="result"
      :session-id="String(route.params.sessionId)"
    />
    <el-empty v-else-if="!loading" description="暂未找到该面试结果" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getFeedback } from '../api/interview'
import InterviewResult from '../components/InterviewResult.vue'
import { practiceModeLabel } from '../utils/interview'

const route = useRoute()
const loading = ref(true)
const result = ref(null)
const difficultyMode = ref('adaptive')
const initialDifficulty = ref('medium')

onMounted(async () => {
  try {
    const data = await getFeedback(route.params.sessionId)
    result.value = data.result
    difficultyMode.value = data.difficulty_mode || 'adaptive'
    initialDifficulty.value = data.initial_difficulty || 'medium'
  } catch (e) {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.report-practice-mode {
  margin: -10px 0 22px;
}
</style>
