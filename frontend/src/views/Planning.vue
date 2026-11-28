<template>
  <div class="planning">
    <page-heading
      eyebrow="FIND YOUR DIRECTION"
      title="把理想岗位，变成清晰路径"
      description="从你的简历出发，对照真实岗位要求，找到下一步值得投入的能力。"
    />
    <ol class="planning-steps" aria-label="规划进度">
      <li
        v-for="(label, i) in ['上传与目标', '分析与匹配', '你的成长方案']"
        :key="label"
        :class="{ current: step === i + 1, done: step > i + 1 }"
        :aria-current="step === i + 1 ? 'step' : undefined"
      >
        <span
          ><el-icon v-if="step > i + 1"><Check /></el-icon
          ><template v-else>0{{ i + 1 }}</template></span
        >{{ label }}<i v-if="i < 2"></i>
      </li>
    </ol>
    <div v-if="step === 1" class="planning-upload-layout">
      <aside class="planning-intro">
        <span class="intro-symbol"
          ><el-icon><Guide /></el-icon
        ></span>
        <h2>了解现在，<br />才能走向下一站。</h2>
        <p>
          不止是修改简历，而是把你的能力与目标岗位放在一起，找到真正需要补齐的部分。
        </p>
        <div
          class="planning-deliverable"
          v-for="(item, i) in [
            '一份清晰的简历能力画像',
            '真实岗位与技能差距对照',
            '按阶段展开的学习与实践计划',
          ]"
          :key="item"
        >
          <span>0{{ i + 1 }}</span
          >{{ item }}
        </div>
      </aside>
      <el-card class="upload-card">
        <h2 class="form-heading">先认识一下你</h2>
        <p class="form-description">上传简历，再告诉我们你想去的方向。</p>
        <el-upload
          drag
          :auto-upload="false"
          :limit="1"
          accept=".pdf,.docx"
          :on-change="handleFileChange"
          :on-exceed="handleExceed"
          :file-list="fileList"
          aria-label="上传 PDF 或 Word 简历"
          ><span class="upload-icon"
            ><el-icon><Upload /></el-icon
          ></span>
          <div class="el-upload__text">点击选择，或将简历拖到这里</div>
          <div class="file-hint">PDF / DOCX · 最大 10 MB</div></el-upload
        >
        <el-form label-position="top" class="goal-form"
          ><el-form-item label="目标职位" required
            ><el-input
              v-model="targetPosition"
              aria-label="目标职位"
              placeholder="例如：AI 产品经理、Java 开发工程师"
              clearable
              maxlength="100" /></el-form-item
          ><el-form-item label="求职类型" required
            ><el-select
              v-model="recruitType"
              aria-label="求职类型"
              placeholder="请选择求职类型"
              style="width: 100%"
              ><el-option
                v-for="item in RECRUIT_TYPES"
                :key="item.value"
                :label="item.label"
                :value="item.value" /></el-select></el-form-item
        ></el-form>
        <el-button
          type="primary"
          size="large"
          :loading="starting"
          :disabled="!selectedFile || !targetPosition.trim() || !recruitType"
          class="analyze-button"
          @click="startAnalysis"
          >{{ starting ? '正在上传简历' : '生成我的成长方案'
          }}<el-icon><ArrowRight /></el-icon
        ></el-button>
        <p class="form-footnote">分析完成后，可在历史记录中随时回看。</p>
      </el-card>
    </div>
    <div v-if="step === 2" class="step-body">
      <el-card class="progress-card" aria-live="polite"
        ><span class="eyebrow">CONNECTING THE DOTS</span
        ><el-progress
          type="circle"
          :percentage="progress"
          :width="140"
          :stroke-width="9"
          color="#167467"
        />
        <h3>{{ statusText }}</h3>
        <p class="sub">{{ currentStepText }}</p>
        <p v-if="!failed && !interrupted" class="progress-note">
          正在整理你的经历与机会，请稍候。
        </p>
        <el-button v-if="failed" type="danger" plain @click="reset"
          >重新开始</el-button
        ><el-button
          v-else-if="interrupted"
          type="primary"
          plain
          @click="router.push('/profile')"
          >前往历史记录继续</el-button
        ></el-card
      >
    </div>
    <div v-if="step === 3" class="step-body">
      <div class="result-actions">
        <span class="micro-label">从认识自己，到知道下一步。</span
        ><el-button size="small" @click="reset">重新规划</el-button>
      </div>
      <el-collapse v-model="activePanels" class="result-collapse">
        <el-collapse-item title="01 / 简历能力画像" name="resume"
          ><div v-if="result?.resume_result">
            <h3>{{ result.resume_result.name || '你的能力画像' }}</h3>
            <p class="sub">
              目标岗位：{{ result.target_position || targetPosition }}
            </p>
            <p v-if="result.recruit_type" class="sub">
              求职类型：{{ recruitTypeLabel(result.recruit_type) }}
            </p>
            <div class="tags">
              <el-tag
                v-for="(s, i) in result.resume_result.skills"
                :key="i"
                size="small"
                >{{ s }}</el-tag
              >
            </div>
            <p
              v-if="result.resume_result.overall_assessment"
              class="assessment"
            >
              {{ result.resume_result.overall_assessment }}
            </p>
          </div></el-collapse-item
        >
        <el-collapse-item title="02 / 真实岗位匹配" name="jobs"
          ><job-matches :jobs="result?.job_result?.jobs || []"
        /></el-collapse-item>
        <el-collapse-item title="03 / 需要补齐的能力" name="gap"
          ><skill-gap-chart
            v-if="result?.skill_gap_result"
            :data="result.skill_gap_result"
        /></el-collapse-item>
        <el-collapse-item title="04 / 你的学习路线" name="plan"
          ><plan-timeline
            v-if="result?.career_plan_result"
            :data="result.career_plan_result"
        /></el-collapse-item>
      </el-collapse>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { uploadResume } from '../api/resume'
import {
  startCareerPlanning,
  getWorkflowStatus,
  getWorkflowResult,
} from '../api/workflow'
import SkillGapChart from '../components/SkillGapChart.vue'
import PlanTimeline from '../components/PlanTimeline.vue'
import JobMatches from '../components/JobMatches.vue'
import { RECRUIT_TYPES, recruitTypeLabel } from '../utils/jobs'

const route = useRoute()
const router = useRouter()
const step = ref(1)
const fileList = ref([])
const selectedFile = ref(null)
const targetPosition = ref('')
const recruitType = ref('intern')
const starting = ref(false)
const runId = ref('')
const failed = ref(false)
const interrupted = ref(false)
const progress = ref(0)
const result = ref(null)
const activePanels = ref(['resume', 'jobs', 'gap', 'plan'])

const STEP_LABELS = {
  parallel_analysis: '正在并行分析简历与搜索岗位',
  resume_analysis: '简历解析',
  job_search: '岗位搜索',
  skill_gap: '技能差距分析',
  career_plan: '生成学习规划',
  summary: '汇总报告',
}
const STEP_PROGRESS = {
  parallel_analysis: 0,
  resume_analysis: 20,
  job_search: 20,
  skill_gap: 60,
  career_plan: 80,
  summary: 100,
}

const statusText = computed(() => {
  if (failed.value) return '分析失败'
  if (interrupted.value) return '任务已中断'
  return progress.value >= 100 ? '分析完成' : 'AI 分析中...'
})
const currentStepText = computed(() => {
  if (failed.value) return '分析暂时未能完成，你可以稍后重新尝试'
  if (interrupted.value) return '本次分析已中断，可从历史记录继续'
  return currentStepName.value ? `当前：${currentStepName.value}` : '准备中...'
})

const currentStepName = ref('')

function handleFileChange(file) {
  selectedFile.value = file.raw
  fileList.value = [file]
}
function handleExceed(files) {
  fileList.value = [files[0]]
  selectedFile.value = files[0].raw
}

async function startAnalysis() {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择简历文件')
    return
  }
  const normalizedTargetPosition = targetPosition.value.trim()
  if (!normalizedTargetPosition) {
    ElMessage.warning('请输入目标岗位')
    return
  }
  if (!RECRUIT_TYPES.some((item) => item.value === recruitType.value)) {
    ElMessage.warning('请选择求职类型')
    return
  }
  starting.value = true
  try {
    // 1. 上传简历
    const resume = await uploadResume(selectedFile.value)
    // 2. 启动规划工作流
    const wf = await startCareerPlanning({
      resume_id: resume.id,
      target_position: normalizedTargetPosition,
      recruit_type: recruitType.value,
    })
    runId.value = wf.run_id
    step.value = 2
    pollStatus()
  } catch (e) {
    // 拦截器已提示
  } finally {
    starting.value = false
  }
}

let timer = null

async function applyWorkflowStatus(status) {
  currentStepName.value = STEP_LABELS[status.current_step] || ''
  progress.value = Math.round(
    status.progress ?? STEP_PROGRESS[status.current_step] ?? 0,
  )

  if (status.status === 'completed') {
    result.value = await getWorkflowResult(runId.value)
    progress.value = 100
    failed.value = false
    interrupted.value = false
    step.value = 3
    return false
  }
  if (status.status === 'failed') {
    failed.value = true
    interrupted.value = false
    step.value = 2
    return false
  }
  if (status.status === 'interrupted') {
    interrupted.value = true
    failed.value = false
    step.value = 2
    return false
  }

  failed.value = false
  interrupted.value = false
  step.value = 2
  return true
}

async function pollStatus() {
  if (!runId.value) return
  const polledRunId = runId.value
  clearTimeout(timer)
  try {
    const status = await getWorkflowStatus(polledRunId)
    // 页面已切换到新建状态或另一个任务时，丢弃旧请求的迟到响应。
    if (runId.value !== polledRunId) return
    if (await applyWorkflowStatus(status)) {
      timer = setTimeout(pollStatus, 2000)
    }
  } catch (e) {
    if (runId.value === polledRunId) failed.value = true
  }
}

async function restoreRequestedPlanning() {
  clearTimeout(timer)
  const requestedRunId =
    typeof route.query.run_id === 'string' ? route.query.run_id : ''

  // 普通 /planning 始终是新建页面。只有历史记录页携带 run_id 时才查看已有任务。
  if (!requestedRunId) {
    resetState()
    return
  }

  try {
    resetState()
    runId.value = requestedRunId
    const status = await getWorkflowStatus(runId.value)
    if (route.query.run_id !== requestedRunId || runId.value !== requestedRunId)
      return
    if (await applyWorkflowStatus(status)) {
      timer = setTimeout(pollStatus, 2000)
    }
  } catch (e) {
    // 请求拦截器负责提示；恢复失败时保留正常的新建规划页面。
  }
}

function resetState() {
  step.value = 1
  runId.value = ''
  result.value = null
  progress.value = 0
  failed.value = false
  interrupted.value = false
  fileList.value = []
  selectedFile.value = null
  targetPosition.value = ''
  recruitType.value = 'intern'
  currentStepName.value = ''
  clearTimeout(timer)
}

function reset() {
  resetState()
  if (route.query.run_id) {
    router.replace({ path: '/planning' })
  }
}

// 同一 Planning 组件内从 ?run_id=... 切回侧边栏 /planning 时不会重新挂载，
// 因此监听 query 变化，确保普通入口立即回到初始页面。
watch(() => route.query.run_id, restoreRequestedPlanning)
onMounted(restoreRequestedPlanning)
onBeforeUnmount(() => clearTimeout(timer))
</script>

<style scoped>
.planning-steps {
  display: flex;
  align-items: center;
  list-style: none;
  background: #edf1e8;
  border: 1px solid #e3e8dc;
  padding: 19px 26px;
  border-radius: 14px;
  margin-bottom: 28px;
}
.planning-steps li {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  color: #8a9683;
  flex: 1;
  white-space: nowrap;
}
.planning-steps li:last-child {
  flex: 0 0 auto;
}
.planning-steps li > span {
  border: 1px solid #ced7c4;
  border-radius: 50%;
  width: 26px;
  height: 26px;
  display: grid;
  place-items: center;
  font-size: 10px;
  flex-shrink: 0;
}
.planning-steps .current {
  color: #285a40;
  font-weight: 600;
}
.planning-steps .current > span {
  background: #315e45;
  border-color: #315e45;
  color: white;
}
.planning-steps .done > span {
  background: #dbe6d0;
  border-color: #dbe6d0;
  color: #527350;
}
.planning-steps i:not(.el-icon) {
  height: 1px;
  background: #d5ddca;
  flex: 1;
  margin: 0 22px 0 12px;
}
.planning-upload-layout {
  display: grid;
  grid-template-columns: 0.85fr 1.15fr;
  gap: 40px;
  max-width: 1000px;
  margin: 35px auto;
}
.planning-intro {
  padding: 24px 20px 20px 12px;
}
.intro-symbol {
  width: 52px;
  height: 52px;
  background: #e6eedd;
  border-radius: 15px;
  color: #537346;
  display: grid;
  place-items: center;
  font-size: 28px;
  margin-bottom: 24px;
}
.planning-intro h2 {
  font-size: 31px;
  line-height: 1.6;
  letter-spacing: -0.04em;
  font-weight: 550;
}
.planning-intro > p {
  font-size: 13px;
  line-height: 1.95;
  color: var(--muted);
  margin: 16px 0 28px;
  max-width: 290px;
}
.planning-deliverable {
  margin: 18px 0;
  font-size: 12px;
  color: #61715c;
  display: flex;
  align-items: center;
  gap: 12px;
}
.planning-deliverable span {
  font-size: 9px;
  color: #9cab8b;
}
.upload-card {
  min-width: 0;
}
.upload-card :deep(.el-card__body) {
  padding: 30px;
}
.form-heading {
  font-size: 19px;
  font-weight: 600;
  margin-bottom: 5px;
}
.form-description {
  font-size: 12px;
  color: var(--muted);
  margin-bottom: 23px;
}
.upload-icon {
  width: 45px;
  height: 45px;
  display: grid;
  place-items: center;
  background: #e9f0e2;
  border-radius: 13px;
  font-size: 24px;
  color: #5b7b50;
  margin: 0 auto 13px;
}
.file-hint {
  font-size: 11px;
  color: #929e89;
  margin-top: 6px;
}
.el-upload__text {
  font-size: 12px;
}
.goal-form {
  margin-top: 25px;
}
.analyze-button {
  width: 100%;
  gap: 20px;
}
.form-footnote {
  color: #87917f;
  font-size: 10px;
  margin-top: 15px;
  text-align: center;
}
.progress-card {
  max-width: 620px;
  margin: 35px auto;
  text-align: center;
  padding: 40px 0;
}
.progress-card .eyebrow {
  margin-bottom: 30px;
}
.progress-card h3 {
  font-weight: 550;
  margin: 22px 0 10px;
}
.progress-note {
  margin-top: 18px;
  color: #929c8a;
  font-size: 12px;
}
.progress-card .el-button {
  margin-top: 20px;
}
.sub {
  color: var(--muted);
  font-size: 13px;
  margin-top: 6px;
}
.result-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin: 5px 0 20px;
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin: 18px 0;
}
.assessment {
  line-height: 1.9;
  background: #f7f9f3;
  padding: 18px;
  border-radius: 10px;
  overflow-wrap: anywhere;
}
@media (max-width: 767px) {
  .planning-steps {
    padding: 16px 12px;
    margin-bottom: 24px;
    justify-content: space-between;
  }
  .planning-steps li {
    flex-direction: column;
    flex: 1 !important;
    font-size: 10px;
    gap: 7px;
  }
  .planning-steps i:not(.el-icon) {
    display: none;
  }
  .planning-upload-layout {
    grid-template-columns: 1fr;
    margin-top: 0;
    gap: 0;
  }
  .planning-intro {
    display: none;
  }
  .upload-card :deep(.el-card__body) {
    padding: 23px 19px;
  }
  .form-heading {
    font-size: 18px;
  }
  .form-description {
    font-size: 12px;
  }
  .progress-card {
    padding: 18px 0;
  }
  .result-actions {
    align-items: flex-start;
  }
  .result-actions .micro-label {
    font-size: 11px;
    max-width: 170px;
  }
  .assessment {
    padding: 14px;
  }
}
</style>
