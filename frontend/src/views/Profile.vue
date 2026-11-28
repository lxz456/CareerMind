<template>
  <div class="profile">
    <page-heading
      eyebrow="YOUR GROWTH, IN CHAPTERS"
      title="每一次准备，都有迹可循"
      description="回到上一次的进度，也回看那些已经完成的成长。"
    />
    <div v-if="historyError" class="history-error" role="alert">
      <span>部分记录暂时未能加载，请稍后重试。</span
      ><el-button link type="primary" @click="loadHistory">重新加载</el-button>
    </div>
    <div v-loading="historyLoading" class="history-grid">
      <section class="history-section">
        <div class="section-heading">
          <h2>
            模拟面试 <span class="history-count">{{ sessions.length }}</span>
          </h2>
          <router-link to="/interview">开始新练习 ↗</router-link>
        </div>
        <div class="panel history-list">
          <el-empty
            v-if="!historyLoading && !historyError && !sessions.length"
            description="还没有面试记录，试着开始第一场练习吧。"
            :image-size="70"
          />
          <article
            v-for="row in sessions"
            :key="row.session_id"
            class="history-item"
          >
            <div class="history-item-top">
              <el-tag :type="sessionStatusType(row.status)" size="small">{{
                sessionStatusLabel(row.status)
              }}</el-tag
              ><span class="history-kind">{{
                { hr: 'HR 面试', technical: '技术面试', mixed: '混合面试' }[
                  row.type
                ] || row.type
              }}</span>
              <span class="history-kind">{{
                practiceModeLabel(row.difficulty_mode, row.initial_difficulty)
              }}</span>
            </div>
            <button class="history-title" @click="goSession(row)">
              {{ row.title }}
            </button>
            <div class="history-meta">
              <span>{{
                String(row.created_at || '')
                  .replace('T', ' ')
                  .slice(0, 16)
              }}</span>
              <div class="history-actions">
                <el-button
                  v-if="row.status !== 'unavailable'"
                  link
                  type="primary"
                  @click="goSession(row)"
                  >{{ row.status === 'completed' ? '查看报告' : '继续面试'
                  }}<el-icon><ArrowRight /></el-icon></el-button
                ><el-popconfirm
                  title="确定删除这条面试历史？"
                  @confirm="removeSession(row)"
                  ><template #reference
                    ><el-button
                      link
                      class="delete-history"
                      aria-label="删除面试记录"
                      ><el-icon><Delete /></el-icon></el-button></template
                ></el-popconfirm>
              </div>
            </div>
          </article>
        </div>
      </section>
      <section class="history-section">
        <div class="section-heading">
          <h2>
            职业规划 <span class="history-count">{{ plans.length }}</span>
          </h2>
          <router-link to="/planning">创建新规划 ↗</router-link>
        </div>
        <div class="panel history-list">
          <el-empty
            v-if="!historyLoading && !historyError && !plans.length"
            description="还没有规划记录，从一份简历开始探索吧。"
            :image-size="70"
          />
          <article v-for="row in plans" :key="row.run_id" class="history-item">
            <div class="history-item-top">
              <el-tag :type="planStatusType(row.status)" size="small">{{
                planStatusLabel(row.status)
              }}</el-tag
              ><span class="history-kind">{{
                recruitTypeLabel(row.recruit_type)
              }}</span>
            </div>
            <button class="history-title" @click="openPlan(row)">
              {{ row.target_position || '职业成长规划' }}
            </button>
            <div class="history-meta">
              <span>{{
                String(row.created_at || '')
                  .replace('T', ' ')
                  .slice(0, 16)
              }}</span>
              <div class="history-actions">
                <el-button link type="primary" @click="openPlan(row)"
                  >{{ isPlanContinuable(row.status) ? '继续规划' : '查看方案'
                  }}<el-icon><ArrowRight /></el-icon></el-button
                ><el-popconfirm
                  title="确定删除这条职业规划历史？"
                  @confirm="removePlan(row)"
                  ><template #reference
                    ><el-button
                      link
                      class="delete-history"
                      aria-label="删除规划记录"
                      ><el-icon><Delete /></el-icon></el-button></template
                ></el-popconfirm>
              </div>
            </div>
          </article>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { listSessions, deleteSession } from '../api/interview'
import {
  listPlanHistory,
  resumeCareerPlanning,
  deletePlan,
} from '../api/workflow'
import { recruitTypeLabel } from '../utils/jobs'
import { practiceModeLabel } from '../utils/interview'

const router = useRouter()
const sessions = ref([])
const plans = ref([])
const historyLoading = ref(false)
const historyError = ref(false)

async function loadHistory() {
  if (historyLoading.value) return
  historyLoading.value = true
  historyError.value = false
  const [interviews, planning] = await Promise.allSettled([
    listSessions(),
    listPlanHistory(),
  ])
  if (interviews.status === 'fulfilled')
    sessions.value = interviews.value.sessions || []
  if (planning.status === 'fulfilled') plans.value = planning.value.plans || []
  historyError.value =
    interviews.status === 'rejected' || planning.status === 'rejected'
  historyLoading.value = false
}
onMounted(loadHistory)

function goSession(row) {
  if (row.status === 'unavailable') {
    ElMessage.warning('该旧面试没有可恢复的状态')
    return
  }
  const suffix = row.status === 'completed' ? '/result' : ''
  router.push(`/interview/${row.session_id}${suffix}`)
}

const sessionStatusLabel = (status) =>
  ({
    completed: '已完成',
    in_progress: '进行中',
    unavailable: '不可恢复',
  })[status] || status

const sessionStatusType = (status) =>
  ({
    completed: 'success',
    in_progress: 'warning',
    unavailable: 'info',
  })[status] || 'info'

const isPlanContinuable = (status) =>
  ['pending', 'running', 'interrupted'].includes(status)

const planStatusLabel = (status) =>
  ({
    pending: '等待中',
    running: '进行中',
    interrupted: '已中断',
    completed: '已完成',
    failed: '失败',
  })[status] || status

const planStatusType = (status) =>
  ({
    pending: 'info',
    running: 'warning',
    interrupted: 'warning',
    completed: 'success',
    failed: 'danger',
  })[status] || 'info'

async function openPlan(row) {
  if (isPlanContinuable(row.status)) {
    // 后端重启遗留的任务不会自动执行；只有用户点击“继续”时才显式恢复。
    if (row.status === 'interrupted' || row.status === 'pending') {
      try {
        const status = await resumeCareerPlanning(row.run_id)
        row.status = status.status
        row.progress = status.progress
        ElMessage.success('职业规划已从中断处继续')
      } catch (e) {
        return
      }
    }
  }
  // 所有历史任务都回到同一个结果页：读取该 run_id 保存的完整结果，不重新生成。
  router.push({ path: '/planning', query: { run_id: row.run_id } })
}

async function removeSession(row) {
  try {
    await deleteSession(row.session_id)
    sessions.value = sessions.value.filter(
      (s) => s.session_id !== row.session_id,
    )
    ElMessage.success('已删除该面试历史')
  } catch (e) {
    // 拦截器已提示
  }
}

async function removePlan(row) {
  try {
    await deletePlan(row.run_id)
    plans.value = plans.value.filter((p) => p.run_id !== row.run_id)
    ElMessage.success('已删除该职业规划历史')
  } catch (e) {
    // 拦截器已提示
  }
}
</script>

<style scoped>
.history-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 15px 18px;
  border: 1px solid #eadfc7;
  background: #fcf8ee;
  color: #9a7b43;
  font-size: 12px;
  border-radius: 12px;
  margin-bottom: 24px;
}

.history-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 24px;
}
.history-section {
  min-width: 0;
}
.history-section > .section-heading {
  margin-top: 0;
}
.history-count {
  display: inline-block;
  font-size: 11px;
  color: #7f9175;
  background: #e9efdf;
  padding: 1px 8px;
  border-radius: 6px;
  margin-left: 7px;
  vertical-align: 2px;
}
.history-list {
  padding: 0 24px;
  min-height: 160px;
}
.history-item {
  padding: 23px 0 19px;
  border-bottom: 1px solid var(--line);
}
.history-item:last-child {
  border: 0;
}
.history-item-top {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
  margin-bottom: 13px;
}
.history-kind {
  font-size: 11px;
  color: #86927e;
}
.history-title {
  display: block;
  text-align: left;
  background: none;
  border: 0;
  color: var(--ink);
  font-size: 15px;
  font-weight: 550;
  line-height: 1.7;
  overflow-wrap: anywhere;
}
.history-title:hover {
  color: var(--brand);
}
.history-meta {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  align-items: center;
  margin-top: 16px;
}
.history-meta > span {
  font-size: 10px;
  color: #8b9784;
}
.history-actions {
  display: flex;
  gap: 16px;
  align-items: center;
}
.history-actions > .el-button {
  font-size: 11px;
  gap: 5px;
}
.delete-history {
  color: #a5ac9d;
}
@media (max-width: 1000px) {
  .history-grid {
    grid-template-columns: 1fr;
    gap: 30px;
  }
}
@media (max-width: 767px) {
  .history-list {
    padding: 0 18px;
  }
  .history-item {
    padding-block: 20px 15px;
  }
  .history-actions {
    gap: 10px;
  }
  .history-title {
    font-size: 14px;
  }
  .history-meta > span {
    font-size: 10px;
  }
  .history-actions .el-button {
    min-height: 40px;
  }
  .history-section > .section-heading > a {
    font-size: 11px;
  }
  .history-grid {
    gap: 32px;
  }
}
</style>
