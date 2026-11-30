<template>
  <div class="plan-timeline">
    <div
      v-if="props.data.overview || props.data.total_months"
      class="plan-overview"
    >
      <h4>
        规划概述
        <el-tag v-if="props.data.total_months" size="small" type="info"
          >预计 {{ props.data.total_months }} 个月</el-tag
        >
      </h4>
      <p v-if="props.data.overview">{{ props.data.overview }}</p>
    </div>
    <div v-if="milestones.length" class="milestones">
      <h4>关键里程碑</h4>
      <ol>
        <li v-for="(milestone, i) in milestones" :key="i">
          {{ formatMilestone(milestone) }}
        </li>
      </ol>
    </div>
    <h4 v-if="props.data.plan?.length" class="monthly-title">月度学习任务</h4>
    <el-timeline v-if="props.data.plan?.length">
      <el-timeline-item
        v-for="month in props.data.plan || []"
        :key="month.month"
        :timestamp="`第 ${month.month} 个月`"
        placement="top"
        type="primary"
        color="#2563eb"
      >
        <el-card shadow="hover">
          <h4>{{ month.theme }}</h4>
          <p class="outcome">{{ month.expected_outcome }}</p>
          <div v-for="(task, i) in month.tasks || []" :key="i" class="task">
            <div class="task-title">
              <el-icon><CaretRight /></el-icon>
              <span>{{ task.title }}</span>
              <el-tag v-if="task.estimated_hours" size="small" type="info">
                {{ task.estimated_hours }}h
              </el-tag>
            </div>
            <p class="task-desc" v-if="task.description">
              {{ task.description }}
            </p>
            <p class="task-idea" v-if="task.project_idea">
              💡 实战项目：{{ task.project_idea }}
            </p>
            <div v-if="(task.resources || []).length" class="resources">
              <el-tag
                v-for="(r, j) in task.resources"
                :key="j"
                size="small"
                class="res-tag"
                :type="r.url ? 'success' : 'info'"
              >
                <a
                  v-if="r.url"
                  :href="r.url"
                  target="_blank"
                  rel="noopener"
                  class="res-link"
                  >{{ r.name || r.type }}</a
                >
                <template v-else>{{ r.name || r.type }}</template>
              </el-tag>
            </div>
          </div>
        </el-card>
      </el-timeline-item>
    </el-timeline>
    <el-empty v-else description="该记录未包含月度任务明细" :image-size="60" />
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  data: { type: Object, default: () => ({}) },
})
const milestones = computed(() =>
  props.data.key_milestones?.length
    ? props.data.key_milestones
    : props.data.milestones || [],
)

function formatMilestone(milestone) {
  if (typeof milestone === 'string') return milestone
  if (!milestone || typeof milestone !== 'object') return ''
  return [milestone.period, milestone.objective].filter(Boolean).join(' — ')
}
</script>

<style scoped>
.res-tag.el-tag--success {
  --el-tag-bg-color: var(--el-color-primary-light-9);
  --el-tag-border-color: var(--el-color-primary-light-7);
  --el-tag-text-color: var(--brand);
}
.plan-overview,
.milestones {
  margin: 0 0 20px;
  color: #515967;
  line-height: 1.7;
}
.plan-overview h4,
.milestones h4,
.monthly-title {
  color: #1e3552;
  margin: 0 0 8px;
}
.plan-overview p {
  margin: 0;
  white-space: pre-wrap;
}
.milestones ol {
  margin: 0;
  padding-left: 22px;
}
.monthly-title {
  margin-bottom: 16px;
}
.outcome {
  color: #747f92;
  font-size: 13px;
  margin: 4px 0 12px;
}
.task {
  border-top: 1px dashed #e4e7ed;
  padding: 10px 0;
}
.task-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
}
.task-desc {
  color: #515967;
  font-size: 13px;
  margin: 4px 0;
}
.task-idea {
  color: #aa853d;
  font-size: 13px;
  margin: 4px 0;
}
.resources {
  margin-top: 6px;
}
.res-tag {
  margin-right: 6px;
  margin-bottom: 4px;
}

.res-link {
  color: inherit; /* 跟随 tag 文字色 */
  text-decoration: none;
}
.res-link:hover {
  text-decoration: underline;
}

/* Mobile reading */
.task-title {
  flex-wrap: wrap;
  overflow-wrap: anywhere;
}
.task-title > span {
  min-width: 0;
}
.task-desc,
.task-idea,
.outcome {
  overflow-wrap: anywhere;
  line-height: 1.9;
}
.resources {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}
.res-tag {
  max-width: 100%;
  height: auto;
  min-height: 27px;
  padding: 4px 9px;
  margin: 0;
}
.res-tag :deep(.el-tag__content) {
  white-space: normal;
  overflow-wrap: anywhere;
}
.res-link {
  overflow-wrap: anywhere;
  line-height: 1.7;
}
@media (max-width: 767px) {
  .task-title {
    font-size: 13px;
  }
  .plan-timeline :deep(.el-card__body) {
    padding: 16px;
  }
  .plan-overview,
  .milestones {
    font-size: 12px;
  }
  .task-idea {
    font-size: 12px;
  }
  .plan-timeline :deep(.el-timeline-item__wrapper) {
    padding-left: 23px;
  }
}
</style>
