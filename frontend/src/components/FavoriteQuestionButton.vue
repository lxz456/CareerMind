<template>
  <el-button size="small" :type="saved ? 'warning' : 'default'" :plain="saved"
             :loading="saving" :disabled="!sessionId || !questionId" @click.stop="toggle">
    <el-icon><StarFilled v-if="saved" /><Star v-else /></el-icon>
    {{ saved ? '已收藏' : '收藏题目' }}
  </el-button>
</template>

<script setup>
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { setQuestionFavorite } from '../api/interview'

const props = defineProps({
  sessionId: { type: String, required: true },
  questionId: { type: String, required: true },
  modelValue: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue'])
const saved = ref(props.modelValue)
const saving = ref(false)
watch(() => [props.questionId, props.modelValue], () => { saved.value = props.modelValue })

async function toggle() {
  if (saving.value) return
  const requestedQuestion = props.questionId
  saving.value = true
  try {
    const result = await setQuestionFavorite(props.sessionId, requestedQuestion, !saved.value)
    if (props.questionId === requestedQuestion) {
      saved.value = result.is_favorited
      emit('update:modelValue', saved.value)
    }
    ElMessage.success(result.is_favorited ? '已收藏到我的题库' : '已取消收藏')
  } catch {
    // 请求拦截器显示错误，收藏状态保持原值。
  } finally {
    saving.value = false
  }
}
</script>
