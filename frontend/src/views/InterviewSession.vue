<template>
  <div class="session">
    <page-heading
      eyebrow="ONE QUESTION AT A TIME"
      title="专注这一题，说出你的思路"
      description="不必急着给出完美答案，清晰的表达从梳理思路开始。"
    />
    <div v-if="totalQuestions" class="progress-bar">
      <div class="progress-caption">
        <span
          >第 <b>{{ currentIndex + 1 }}</b> / {{ totalQuestions }} 题</span
        ><span class="answered-count"
          >{{ practiceModeLabel(difficultyMode, initialDifficulty) }} · 已回答
          {{ answeredCount }} 轮</span
        >
      </div>
      <el-progress
        :percentage="progressPct"
        :stroke-width="5"
        :show-text="false"
        color="#4e7fcb"
      />
    </div>
    <div
      v-if="loading"
      class="empty-state"
      v-loading="true"
      aria-label="正在恢复面试"
    ></div>
    <div v-else-if="!totalQuestions" class="empty-state">
      <el-empty description="暂未生成面试题"
        ><el-button type="primary" @click="$router.push('/interview')"
          >返回重试</el-button
        ></el-empty
      >
    </div>
    <el-card v-else class="question-card"
      ><div class="question-toolbar">
        <div class="q-header">
          <el-tag size="small" :type="typeColor">{{ typeLabel }}</el-tag
          ><el-tag v-if="currentQ?.difficulty" size="small" type="info">{{
            difficultyLabel
          }}</el-tag
          ><el-tag v-if="currentQ?.is_follow_up" size="small" type="warning"
            >深入追问</el-tag
          >
        </div>
        <favorite-question-button
          v-if="currentQ?.question_id"
          :session-id="sessionId"
          :question-id="currentQ.question_id"
          v-model="currentQ.is_favorited"
        />
      </div>
      <h2 class="question-text">{{ currentQ?.question }}</h2>
      <div class="answer-label">
        <label for="interview-answer">你的回答</label
        ><span>{{ answer.length }} 字</span>
      </div>
      <el-input
        id="interview-answer"
        v-model="answer"
        :disabled="submitting"
        type="textarea"
        :rows="7"
        placeholder="可以先给出结论，再补充原因、过程或实际例子……"
        class="answer-input"
        @keydown.ctrl.enter.prevent="submit"
        @keydown.meta.enter.prevent="submit"
      />
      <div class="actions">
        <span class="keyboard-hint">Ctrl / ⌘ + Enter 提交</span
        ><el-button
          type="primary"
          size="large"
          :loading="submitting"
          :disabled="!answer.trim()"
          @click="submit"
          >{{ submitting ? '正在分析回答' : '提交回答'
          }}<el-icon><ArrowRight /></el-icon
        ></el-button>
      </div>
      <div
        v-if="streamMessage"
        class="stream-status"
        role="status"
        aria-live="polite"
      >
        <el-icon v-if="submitting" class="is-loading"><Loading /></el-icon
        ><span>{{ streamMessage }}</span>
      </div></el-card
    >
    <el-card v-if="lastFeedback" class="feedback-card"
      ><template #header
        ><div class="fb-header">
          <span>上一题 · 回答复盘</span
          ><interview-score
            :score="lastFeedback.score"
          /><favorite-question-button
            v-if="lastFeedback.question_id"
            :session-id="sessionId"
            :question-id="lastFeedback.question_id"
            v-model="lastFeedback.is_favorited"
          /></div
      ></template>
      <p class="fb-comment">{{ lastFeedback.comments }}</p>
      <div class="feedback-columns">
        <section
          v-if="lastFeedback.strengths?.length"
          class="fb-section strengths"
        >
          <b>做得好的地方</b>
          <ul>
            <li v-for="(s, i) in lastFeedback.strengths" :key="i">{{ s }}</li>
          </ul>
        </section>
        <section
          v-if="lastFeedback.improvements?.length"
          class="fb-section improvements"
        >
          <b>下一次，可以更好</b>
          <ul>
            <li v-for="(s, i) in lastFeedback.improvements" :key="i">
              {{ s }}
            </li>
          </ul>
        </section>
      </div>
      <details v-if="lastFeedback.model_answer" class="reference-disclosure">
        <summary>展开参考回答</summary>
        <p class="model-answer">{{ lastFeedback.model_answer }}</p>
      </details></el-card
    >
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getFeedback, streamAnswer } from '../api/interview'
import FavoriteQuestionButton from '../components/FavoriteQuestionButton.vue'
import InterviewScore from '../components/InterviewScore.vue'
import { practiceModeLabel } from '../utils/interview'

const route = useRoute()
const router = useRouter()
const sessionId = route.params.sessionId

// 会话初始状态：从 start 接口返回，存 localStorage 以便刷新恢复
const init = JSON.parse(localStorage.getItem(`interview_${sessionId}`) || '{}')

const interviewType = ref(init.interview_type || '')
const difficultyMode = ref(init.difficulty_mode || 'adaptive')
const initialDifficulty = ref(init.initial_difficulty || 'medium')
const currentQ = ref(init.current_question || null)
const currentIndex = ref(init.current_question_index || 0)
const totalQuestions = ref(init.total_questions || 0)
const answeredCount = ref(init.answered_count || 0)
const typeLabel = computed(
  () =>
    ({ hr: 'HR 面试', technical: '技术面试', mixed: '混合面试' })[
      interviewType.value
    ] || '面试',
)
const lastFeedback = ref(null)
const loading = ref(true)

const answer = ref('')
const submitting = ref(false)
const streamMessage = ref('')

const typeColor = computed(
  () =>
    ({ hr: 'success', technical: 'primary', mixed: 'danger' })[
      interviewType.value
    ] || 'primary',
)
const difficultyLabel = computed(
  () =>
    ({ easy: '简单', medium: '中等', hard: '困难' })[
      currentQ.value?.difficulty
    ] || '',
)
const progressPct = computed(() =>
  totalQuestions.value
    ? Math.round((currentIndex.value / totalQuestions.value) * 100)
    : 0,
)

// 每步保存会话状态，刷新可恢复
function persistSession() {
  localStorage.setItem(
    `interview_${sessionId}`,
    JSON.stringify({
      interview_type: interviewType.value,
      difficulty_mode: difficultyMode.value,
      initial_difficulty: initialDifficulty.value,
      current_question: currentQ.value,
      current_question_index: currentIndex.value,
      total_questions: totalQuestions.value,
      answered_count: answeredCount.value,
    }),
  )
}

async function submit() {
  if (submitting.value || !answer.value.trim()) return
  submitting.value = true
  streamMessage.value = '正在提交回答'
  try {
    const resp = await streamAnswer(sessionId, answer.value, (event) => {
      if (event.message) streamMessage.value = event.message
    }, currentQ.value?.question_id)
    lastFeedback.value = resp.last_feedback || null
    answeredCount.value = resp.answered_count || 0
    difficultyMode.value = resp.difficulty_mode || difficultyMode.value
    initialDifficulty.value = resp.initial_difficulty || initialDifficulty.value
    if (resp.status === 'completed') {
      localStorage.removeItem(`interview_${sessionId}`)
      ElMessage.success('面试完成！')
      router.push(`/interview/${sessionId}/result`)
      return
    }
    // 更新到下一题
    currentIndex.value = resp.current_question_index
    currentQ.value = resp.current_question
    totalQuestions.value = resp.total_questions
    answer.value = ''
    streamMessage.value = ''
    persistSession()
  } catch (e) {
    if (e.status === 409 || e.status === 400) {
      try {
        const latest = await getFeedback(sessionId)
        if (latest.status === 'completed') {
          router.replace(`/interview/${sessionId}/result`)
          return
        }
        const changed = latest.current_question?.question_id !== currentQ.value?.question_id
        currentQ.value = latest.current_question
        currentIndex.value = latest.current_question_index
        answeredCount.value = latest.answered_count || 0
        lastFeedback.value = latest.last_feedback || null
        if (changed) answer.value = ''
        persistSession()
        ElMessage.warning('会话已同步，请按当前题目继续作答')
        return
      } catch { /* Keep the answer if synchronization failed. */ }
    }
    ElMessage.error(e.message || '面试处理失败')
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  try {
    // The server-side checkpoint is authoritative after a refresh or re-login.
    const session = await getFeedback(sessionId)
    if (session.status === 'completed') {
      localStorage.removeItem(`interview_${sessionId}`)
      router.replace(`/interview/${sessionId}/result`)
      return
    }
    interviewType.value = session.interview_type
    difficultyMode.value = session.difficulty_mode || 'adaptive'
    initialDifficulty.value = session.initial_difficulty || 'medium'
    currentQ.value = session.current_question
    currentIndex.value = session.current_question_index
    totalQuestions.value = session.total_questions
    answeredCount.value = session.answered_count || 0
    persistSession()
  } catch (e) {
    // The interceptor reports unavailable/deleted sessions.
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.session {
  max-width: 920px;
  margin: 0 auto;
}
.progress-bar {
  padding: 19px 0 26px;
}
.progress-caption {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  margin-bottom: 12px;
  color: var(--muted);
}
.progress-caption b {
  font-size: 20px;
  color: var(--ink);
  font-weight: 600;
  margin: 0 2px;
}
.answered-count {
  font-size: 11px;
  align-self: end;
  max-width: 65%;
  text-align: right;
}
.empty-state {
  min-height: 200px;
}
.question-card {
  margin-bottom: 24px;
}
.question-card :deep(.el-card__body) {
  padding: 30px;
}
.question-toolbar {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-bottom: 24px;
}
.q-header {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}
.question-text {
  font-size: 21px;
  font-weight: 550;
  line-height: 1.9;
  color: var(--ink);
  margin: 0 0 28px;
  overflow-wrap: anywhere;
}
.answer-label {
  display: flex;
  justify-content: space-between;
  margin-bottom: 11px;
  font-size: 12px;
  font-weight: 550;
}
.answer-label > span {
  font-size: 11px;
  color: #8993a3;
  font-weight: 400;
}
.answer-input {
  margin-bottom: 20px;
}
.answer-input :deep(.el-textarea__inner) {
  background: #f7f8fb;
  padding: 17px 19px;
}
.actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 15px;
}
.keyboard-hint {
  font-size: 10px;
  color: #8d96a5;
}
.actions .el-button {
  gap: 20px;
  min-width: 155px;
}
.stream-status {
  display: flex;
  align-items: center;
  gap: 7px;
  justify-content: flex-end;
  margin-top: 15px;
  color: var(--brand);
  font-size: 12px;
}
.fb-header {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 14px;
}
.fb-header > span {
  margin-right: auto;
  font-size: 14px;
}
.fb-comment {
  color: var(--muted);
  font-size: 13px;
  line-height: 1.9;
}
.feedback-columns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
  margin-top: 20px;
}
.fb-section {
  padding: 18px;
  background: #ebeff6;
  border-radius: 12px;
  font-size: 12px;
}
.fb-section b {
  color: #4e5e7a;
  font-weight: 600;
}
.fb-section ul {
  padding-left: 16px;
  margin-top: 10px;
  line-height: 1.9;
  color: #5c6676;
}
.improvements {
  background: #faf5eb;
}
.improvements b {
  color: #9b7a40;
}
.improvements ul {
  color: #877650;
}
.reference-disclosure {
  margin-top: 22px;
  border-top: 1px solid var(--line);
  padding-top: 18px;
}
.reference-disclosure summary {
  cursor: pointer;
  font-size: 12px;
  color: var(--brand);
  padding-block: 5px;
}
.model-answer {
  white-space: pre-wrap;
  background: #f3f5f9;
  padding: 20px;
  border-radius: 12px;
  color: #4d5767;
  font-size: 13px;
  line-height: 2;
  margin-top: 14px;
  overflow-wrap: anywhere;
}
@media (max-width: 767px) {
  .session > .page-heading {
    margin-bottom: 8px;
  }
  .question-card :deep(.el-card__body) {
    padding: 22px 18px;
  }
  .question-text {
    font-size: 17px;
    margin-bottom: 23px;
  }
  .question-toolbar {
    align-items: flex-start;
    gap: 8px;
    margin-bottom: 22px;
  }
  .question-toolbar > .el-button {
    flex-shrink: 0;
    font-size: 10px;
    padding-inline: 8px;
  }
  .q-header {
    gap: 5px;
  }
  .q-header :deep(.el-tag) {
    font-size: 10px;
  }
  .feedback-columns {
    grid-template-columns: 1fr;
    gap: 12px;
  }
  .keyboard-hint {
    display: none;
  }
  .actions .el-button {
    width: 100%;
    min-height: 47px;
  }
  .fb-header {
    gap: 12px;
  }
  .fb-header > span {
    font-size: 13px;
  }
  .fb-header :deep(.el-rate__icon) {
    font-size: 13px;
    margin-right: 1px;
  }
  .fb-header :deep(.score-number) {
    font-size: 12px;
  }
  .fb-header > .el-button {
    margin-left: auto;
  }
  .model-answer {
    padding: 15px;
  }
  .answer-input :deep(.el-textarea__inner) {
    padding: 14px;
  }
}
</style>
