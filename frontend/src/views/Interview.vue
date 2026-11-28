<template>
  <div class="interview">
    <page-heading
      eyebrow="PRACTICE MAKES PROGRESS"
      title="下一场面试，从这里练起"
      description="选好方向，认真回答。每一题，都是发现与改进的机会。"
    />
    <div class="setup-layout">
      <section class="setup-main">
        <div class="section-label">
          <span>01</span>
          <h2>选择面试方向</h2>
        </div>
        <div class="type-cards" role="group" aria-label="面试方向">
          <button
            v-for="t in types"
            :key="t.value"
            class="type-card"
            :class="{ active: selectedType === t.value }"
            :aria-pressed="selectedType === t.value"
            @click="selectedType = t.value"
          >
            <span class="type-icon"
              ><el-icon><component :is="t.icon" /></el-icon></span
            ><span class="type-copy"
              ><b>{{ t.label }}</b
              ><small>{{ t.desc }}</small></span
            ><span class="selection-dot"
              ><el-icon v-if="selectedType === t.value"><Check /></el-icon
            ></span>
          </button>
        </div>
        <section class="panel config-card">
          <div class="section-label">
            <span>02</span>
            <h2>设置本次练习</h2>
          </div>
          <el-form label-position="top" @submit.prevent="start">
            <el-form-item label="目标岗位" required
              ><el-input
                id="job-title"
                v-model="jobTitle"
                aria-label="目标岗位"
                placeholder="例如：AI 产品经理、Java 开发工程师"
                clearable
                maxlength="100"
            /></el-form-item>
            <div class="config-split">
              <div class="config-field">
                <label>出题模式</label
                ><el-radio-group v-model="questionMode" aria-label="出题模式"
                  ><el-radio-button value="review">复习巩固</el-radio-button
                  ><el-radio-button value="advanced"
                    >进阶提升</el-radio-button
                  ></el-radio-group
                >
              </div>
              <div class="config-field">
                <label
                  >基础题数量
                  <span class="count-pill">{{ questionCount }} 题</span></label
                ><el-slider
                  v-model="questionCount"
                  :min="3"
                  :max="10"
                  show-stops
                  aria-label="基础题数量"
                />
              </div>
            </div>
            <div class="start-row">
              <span
                ><el-icon><CircleCheck /></el-icon>
                回答后获得评分与具体建议</span
              ><el-button
                native-type="submit"
                type="primary"
                size="large"
                :loading="starting"
                :disabled="!jobTitle.trim()"
                >{{ starting ? '正在准备第一题' : '开始我的模拟面试' }}
                <el-icon><ArrowRight /></el-icon
              ></el-button>
            </div>
          </el-form>
        </section>
      </section>
      <aside class="practice-note">
        <span class="eyebrow">BEFORE YOU START</span>
        <h3>放轻松，<br />这里允许不完美。</h3>
        <p>
          一次练习，不是一次定论。<br />把思路说清楚，比寻找“标准答案”更重要。
        </p>
        <div class="note-rule"></div>
        <div
          v-for="(tip, i) in [
            '先说结论，再展开你的思路',
            '用实际经历，让表达更具体',
            '收藏好问题，留给下次复习',
          ]"
          :key="tip"
          class="practice-tip"
        >
          <span>0{{ i + 1 }}</span
          >{{ tip }}
        </div>
        <el-icon class="note-art"><ChatLineRound /></el-icon>
      </aside>
    </div>
    <el-dialog
      v-model="modeDialogVisible"
      title="选择本次练习方式"
      width="min(680px, calc(100vw - 32px))"
      class="practice-mode-dialog"
      modal-class="practice-mode-overlay"
      align-center
      append-to-body
      :close-on-click-modal="!starting"
      :close-on-press-escape="!starting"
      :show-close="!starting"
      :before-close="closeModeDialog"
    >
      <p class="mode-intro">准备好了，就选一个适合今天的练习节奏。</p>
      <div class="mode-cards" role="group" aria-label="练习方式">
        <button
          type="button"
          class="mode-card"
          :class="{ chosen: difficultyMode === 'fixed' }"
          :aria-pressed="difficultyMode === 'fixed'"
          :disabled="starting"
          @click="selectMode('fixed')"
        >
          <span class="mode-card-top"
            ><span class="mode-icon"
              ><el-icon><Aim /></el-icon></span
            ><span class="mode-radio"
              ><el-icon v-if="difficultyMode === 'fixed'"
                ><Check /></el-icon></span
          ></span>
          <b>固定练习</b><span class="mode-subtitle">自己掌控练习强度</span>
          <p>选择一个难度，整场保持一致，专注巩固与复习。</p>
        </button>
        <button
          type="button"
          class="mode-card"
          :class="{ chosen: difficultyMode === 'adaptive' }"
          :aria-pressed="difficultyMode === 'adaptive'"
          :disabled="starting"
          @click="selectMode('adaptive')"
        >
          <span class="mode-card-top"
            ><span class="mode-icon challenge"
              ><el-icon><TrendCharts /></el-icon></span
            ><span class="mode-radio"
              ><el-icon v-if="difficultyMode === 'adaptive'"
                ><Check /></el-icon></span
          ></span>
          <b>自适应挑战</b><span class="mode-subtitle">跟随表现，逐步挑战</span>
          <p>从中等难度开始，系统根据每轮表现自动升降难度。</p>
        </button>
      </div>
      <fieldset v-if="difficultyMode === 'fixed'" class="fixed-difficulty">
        <legend>选择基础题难度</legend>
        <div class="difficulty-options" role="group" aria-label="固定难度">
          <button
            v-for="item in fixedLevels"
            :key="item.value"
            type="button"
            :class="{ chosen: fixedDifficulty === item.value }"
            :aria-pressed="fixedDifficulty === item.value"
            :disabled="starting"
            @click="fixedDifficulty = item.value"
          >
            <b>{{ item.label }}</b
            ><span>{{ item.description }}</span>
          </button>
        </div>
      </fieldset>
      <div v-else-if="difficultyMode === 'adaptive'" class="adaptive-detail">
        <b>难度随本题表现调整</b>
        <div class="adaptive-bands">
          <span>薄弱<small>降低一档</small></span
          ><span>及格<small>保持难度</small></span
          ><span>优秀<small>提高一档</small></span>
        </div>
      </div>
      <el-alert
        v-if="startError"
        :title="startError"
        type="error"
        :closable="false"
        show-icon
        class="mode-start-error"
      />
      <template #footer>
        <div class="mode-footer">
          <span class="mode-summary"
            >{{ jobTitle }} · {{ questionCount }} 道基础题</span
          >
          <div class="mode-actions">
            <el-button :disabled="starting" @click="modeDialogVisible = false"
              >返回调整</el-button
            ><el-button
              type="primary"
              :loading="starting"
              :disabled="!difficultyMode"
              @click="confirmStart"
              >{{ starting ? '正在准备第一题' : '确认，开始面试'
              }}<el-icon><ArrowRight /></el-icon
            ></el-button>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { startInterview } from '../api/interview'

const router = useRouter()

const types = [
  {
    value: 'hr',
    label: 'HR 面试',
    desc: '项目经历、职业规划、行为面试',
    icon: 'User',
    color: '#638963',
  },
  {
    value: 'technical',
    label: '技术面试',
    desc: '技术深度、编程能力、框架原理',
    icon: 'Cpu',
    color: '#167467',
  },
  {
    value: 'mixed',
    label: '混合面试',
    desc: 'HR 与技术题交替，综合评估',
    icon: 'Aim',
    color: '#bd6157',
  },
]

const selectedType = ref('technical')
const questionCount = ref(5)
const questionMode = ref('review')
const jobTitle = ref('')
const starting = ref(false)
const modeDialogVisible = ref(false)
const difficultyMode = ref('')
const fixedDifficulty = ref('medium')
const startError = ref('')
const fixedLevels = [
  { value: 'easy', label: '简单', description: '基础概念' },
  { value: 'medium', label: '中等', description: '原理与应用' },
  { value: 'hard', label: '困难', description: '深入与取舍' },
]

function start() {
  if (starting.value) return
  if (!jobTitle.value.trim()) {
    ElMessage.warning('请输入目标岗位')
    return
  }
  startError.value = ''
  modeDialogVisible.value = true
}

function selectMode(mode) {
  difficultyMode.value = mode
  startError.value = ''
}

function closeModeDialog(done) {
  if (!starting.value) done()
}

async function confirmStart() {
  if (starting.value || !difficultyMode.value) return
  const normalizedJobTitle = jobTitle.value.trim()
  if (!normalizedJobTitle) return
  starting.value = true
  startError.value = ''
  try {
    const session = await startInterview({
      interview_type: selectedType.value,
      question_count: questionCount.value,
      job_title: normalizedJobTitle,
      question_mode: questionMode.value,
      difficulty_mode: difficultyMode.value,
      difficulty:
        difficultyMode.value === 'fixed' ? fixedDifficulty.value : 'medium',
    })
    // 把面试会话初始化数据存入 localStorage，供 InterviewSession 读取（刷新可恢复）
    localStorage.setItem(
      `interview_${session.session_id}`,
      JSON.stringify({
        interview_type: session.interview_type,
        difficulty_mode: session.difficulty_mode || difficultyMode.value,
        initial_difficulty:
          session.initial_difficulty ||
          (difficultyMode.value === 'fixed' ? fixedDifficulty.value : 'medium'),
        current_question: session.current_question,
        current_question_index: session.current_question_index,
        total_questions: session.total_questions,
        answered_count: session.answered_count || 0,
      }),
    )
    router.push(`/interview/${session.session_id}`)
  } catch (e) {
    startError.value =
      typeof e.response?.data?.detail === 'string'
        ? e.response.data.detail
        : '面试暂时未能开始，请重试。'
  } finally {
    starting.value = false
  }
}
</script>

<style scoped>
:global(.practice-mode-overlay) {
  background: rgba(32, 52, 43, 0.28);
  backdrop-filter: blur(7px);
  -webkit-backdrop-filter: blur(7px);
}
.mode-intro {
  font-size: 13px;
  color: var(--muted);
  margin: 4px 0 22px;
}
.mode-cards {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
}
.mode-card {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  border: 1px solid var(--line);
  border-radius: 15px;
  padding: 20px;
  text-align: left;
  background: #fff;
  color: var(--ink);
  transition:
    border-color 0.2s,
    background 0.2s;
  min-width: 0;
}
.mode-card.chosen {
  border-color: #568367;
  box-shadow: 0 0 0 1px #568367;
  background: #f0f5e9;
}
.mode-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 17px;
}
.mode-icon {
  display: grid;
  place-items: center;
  width: 39px;
  height: 39px;
  border-radius: 11px;
  color: #678357;
  background: #eef3e5;
  font-size: 23px;
}
.mode-icon.challenge {
  color: #a18246;
  background: #f8efdf;
}
.mode-radio {
  display: grid;
  place-items: center;
  width: 17px;
  height: 17px;
  border: 1px solid #c9d5c4;
  border-radius: 50%;
  font-size: 11px;
}
.chosen .mode-radio {
  background: #397558;
  border-color: #397558;
  color: white;
}
.mode-card > b {
  display: block;
  font-size: 17px;
  font-weight: 600;
  margin-bottom: 4px;
}
.mode-subtitle {
  color: #7c8d70;
  font-size: 11px;
}
.mode-card p {
  font-size: 12px;
  color: var(--muted);
  line-height: 1.85;
  margin-top: 12px;
}
.fixed-difficulty {
  border: 0;
  margin: 23px 0 0;
  padding: 0;
  min-width: 0;
}
.fixed-difficulty legend {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 13px;
}
.difficulty-options {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}
.difficulty-options button {
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 12px 8px;
  background: #fafbf7;
  color: var(--ink);
}
.difficulty-options b {
  font-size: 13px;
  display: block;
  font-weight: 550;
}
.difficulty-options span {
  display: block;
  font-size: 10px;
  color: var(--muted);
  margin-top: 3px;
}
.difficulty-options .chosen {
  border-color: #568367;
  color: var(--brand);
  background: #edf4e5;
}
.adaptive-detail {
  margin-top: 23px;
  padding: 18px;
  border: 1px solid #e7ecdf;
  background: #f7f9f2;
  border-radius: 12px;
}
.adaptive-detail > b {
  font-size: 12px;
  font-weight: 600;
}
.adaptive-bands {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 6px;
  margin-top: 16px;
  text-align: center;
  font-size: 11px;
  color: #57724d;
}
.adaptive-bands small {
  display: block;
  color: var(--muted);
  font-size: 10px;
  margin-top: 5px;
}
.mode-start-error {
  margin-top: 15px;
}
.mode-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}
.mode-summary {
  text-align: left;
  font-size: 11px;
  color: #839476;
  overflow-wrap: anywhere;
  min-width: 0;
}
.mode-actions {
  display: flex;
  gap: 10px;
  flex-shrink: 0;
}
@media (max-width: 767px) {
  .mode-intro {
    font-size: 12px;
    margin-bottom: 18px;
  }
  .mode-cards {
    gap: 10px;
  }
  .mode-card {
    padding: 15px 13px;
    border-radius: 12px;
  }
  .mode-card > b {
    font-size: 15px;
  }
  .mode-card p {
    font-size: 11px;
    margin-top: 10px;
  }
  .mode-subtitle {
    font-size: 10px;
  }
  .mode-icon {
    width: 34px;
    height: 34px;
    font-size: 20px;
  }
  .mode-card-top {
    margin-bottom: 13px;
  }
  .mode-footer {
    flex-direction: column;
    gap: 12px;
    align-items: stretch;
  }
  .mode-summary {
    font-size: 11px;
  }
  .mode-actions {
    display: grid;
    grid-template-columns: 0.8fr 1.2fr;
    gap: 10px;
  }
  .mode-actions > .el-button {
    padding-inline: 12px;
    min-height: 44px;
  }
  .adaptive-detail {
    padding: 15px 12px;
  }
}
.setup-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 248px;
  gap: 26px;
}
.setup-main {
  min-width: 0;
}
.section-label {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
}
.section-label > span {
  font-size: 10px;
  background: #edf2e7;
  color: #52754e;
  border-radius: 6px;
  padding: 3px 7px;
}
.section-label h2 {
  font-size: 15px;
  font-weight: 600;
}
.type-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 24px;
}
.type-card {
  position: relative;
  border: 1px solid var(--line);
  border-radius: 15px;
  padding: 22px 16px;
  text-align: left;
  background: white;
  color: var(--ink);
  min-width: 0;
  transition:
    border-color 0.2s,
    background 0.2s;
}
.type-card.active {
  border-color: #568367;
  background: #f0f5e9;
  box-shadow: 0 0 0 1px #568367;
}
.type-icon {
  display: grid;
  place-items: center;
  color: #5b7760;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: #f0f3ea;
  font-size: 22px;
  margin-bottom: 16px;
}
.type-card b {
  display: block;
  font-size: 15px;
}
.type-card small {
  display: block;
  font-size: 11px;
  line-height: 1.7;
  color: var(--muted);
  margin-top: 7px;
}
.selection-dot {
  position: absolute;
  right: 14px;
  top: 16px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 1px solid #cad5c5;
}
.active .selection-dot {
  background: #3a7556;
  border-color: #3a7556;
  color: white;
  display: grid;
  place-items: center;
  font-size: 11px;
}
.config-card {
  padding: 26px;
}
.config-split {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 28px;
  margin: 24px 0 30px;
}
.config-field > label {
  display: block;
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 12px;
}
.config-field .el-radio-group {
  display: flex;
}
.config-field :deep(.el-radio-button) {
  flex: 1;
}
.config-field :deep(.el-radio-button__inner) {
  width: 100%;
}
.count-pill {
  float: right;
  color: var(--brand);
  font-size: 12px;
}
.start-row {
  border-top: 1px solid var(--line);
  padding-top: 22px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.start-row > span {
  font-size: 10px;
  color: var(--muted);
  display: flex;
  gap: 5px;
  align-items: center;
}
.start-row .el-button {
  gap: 14px;
}
.practice-note {
  align-self: start;
  background: #ecefdf;
  border: 1px solid #e2e6d4;
  padding: 27px 24px;
  border-radius: 18px;
  position: relative;
  overflow: hidden;
}
.practice-note .eyebrow {
  color: #798467;
  font-size: 9px;
}
.practice-note h3 {
  font-size: 25px;
  line-height: 1.6;
  font-weight: 550;
  letter-spacing: -0.025em;
  margin: 20px 0 12px;
}
.practice-note p {
  color: #7a856c;
  font-size: 12px;
  line-height: 1.9;
}
.note-rule {
  height: 1px;
  background: #d9dfcb;
  margin: 24px 0;
}
.practice-tip {
  display: flex;
  gap: 8px;
  margin: 14px 0;
  font-size: 11px;
  color: #5c7055;
}
.practice-tip span {
  font-size: 9px;
  color: #95a180;
}
.note-art {
  font-size: 70px;
  color: #cbd4b7;
  display: block;
  margin: 36px 0 0 auto;
}
@media (max-width: 1160px) {
  .setup-layout {
    grid-template-columns: minmax(0, 1fr);
  }
  .practice-note {
    display: none;
  }
}
@media (max-width: 767px) {
  .type-cards {
    grid-template-columns: 1fr;
    gap: 10px;
  }
  .type-card {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 17px 18px;
  }
  .type-icon {
    margin-bottom: 0;
    flex-shrink: 0;
  }
  .type-copy {
    padding-right: 20px;
  }
  .type-card b {
    font-size: 14px;
  }
  .type-card small {
    margin-top: 4px;
  }
  .selection-dot {
    top: calc(50% - 8px);
    right: 18px;
  }
  .config-card {
    padding: 22px 18px;
    border-radius: 16px;
  }
  .config-split {
    grid-template-columns: 1fr;
    gap: 24px;
    margin-top: 22px;
  }
  .start-row {
    flex-direction: column-reverse;
    gap: 16px;
  }
  .start-row > .el-button {
    width: 100%;
  }
  .section-label {
    margin-bottom: 16px;
  }
}
</style>
