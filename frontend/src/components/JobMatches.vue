<template>
  <div v-if="jobs.length" class="job-matches">
    <article
      v-for="(job, i) in jobs"
      :key="job.source_url || i"
      class="job-match"
    >
      <div class="job-heading">
        <span class="company-mark">{{
          (job.company || '岗').slice(0, 1)
        }}</span>
        <div class="job-copy">
          <h3>{{ job.title }}</h3>
          <p>{{ job.company || '公司信息未提供' }}</p>
        </div>
        <el-tag size="small">{{ recruitTypeLabel(job.recruit_type) }}</el-tag>
      </div>
      <p class="job-reason">{{ job.reason }}</p>
      <div class="job-actions">
        <span class="job-score"
          >相关度
          <b>{{
            job.score_evaluated === false
              ? '待评估'
              : Math.round((job.score || 0) * 100) + '%'
          }}</b></span
        ><el-link
          v-if="originalJobUrl(job.source_url)"
          :href="originalJobUrl(job.source_url)"
          target="_blank"
          rel="noopener noreferrer"
          type="primary"
          >查看原始岗位<el-icon><TopRight /></el-icon></el-link
        ><span v-else class="source-note">未提供原始链接</span>
      </div>
      <details
        v-if="
          job.data_as_of ||
          job.availability_label ||
          job.source_warnings?.length
        "
        class="source-details"
      >
        <summary>来源与更新信息</summary>
        <p v-if="job.data_as_of" class="source-note">
          数据更新：{{ job.data_as_of }}
        </p>
        <p v-if="job.availability_label" class="source-note">
          {{ job.availability_label }}
        </p>
        <p
          v-for="warning in job.source_warnings || []"
          :key="warning"
          class="source-note"
        >
          {{ warning }}
        </p>
      </details>
    </article>
  </div>
  <el-empty
    v-else
    description="当前岗位数据未找到匹配结果，请调整目标职位或求职类型"
    :image-size="60"
  />
</template>

<script setup>
import { originalJobUrl, recruitTypeLabel } from '../utils/jobs'

defineProps({ jobs: { type: Array, default: () => [] } })
</script>

<style scoped>
.job-matches {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}
.job-match {
  padding: 20px;
  border: 1px solid var(--line);
  border-radius: 12px;
  min-width: 0;
}
.job-heading {
  display: flex;
  align-items: flex-start;
  gap: 11px;
}
.company-mark {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 35px;
  height: 35px;
  background: #ebf1e6;
  color: #78916a;
  border-radius: 9px;
  font-size: 13px;
}
.job-copy {
  flex: 1;
  min-width: 0;
}
.job-copy h3 {
  font-size: 13px;
  line-height: 1.7;
  overflow-wrap: anywhere;
  font-weight: 600;
}
.job-copy p {
  font-size: 11px;
  color: var(--muted);
  margin-top: 5px;
}
.job-reason {
  font-size: 12px;
  line-height: 1.9;
  color: var(--muted);
  margin: 16px 0;
  overflow-wrap: anywhere;
}
.job-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}
.job-score {
  font-size: 11px;
  color: #8a9780;
}
.job-score b {
  color: #67855a;
  margin-left: 5px;
  font-size: 12px;
}
.job-actions .el-link {
  font-size: 11px;
  gap: 4px;
  min-height: 30px;
}
.source-details {
  margin-top: 12px;
  border-top: 1px solid var(--line);
  padding-top: 10px;
}
.source-details summary {
  cursor: pointer;
  color: #8a9780;
  font-size: 10px;
}
.source-note {
  font-size: 10px;
  color: #8a9780;
  line-height: 1.8;
  overflow-wrap: anywhere;
}
@media (max-width: 767px) {
  .job-matches {
    grid-template-columns: 1fr;
    gap: 12px;
  }
  .job-match {
    padding: 16px;
  }
  .company-mark {
    display: none;
  }
  .job-actions .el-link {
    min-height: 40px;
    font-size: 12px;
  }
  .source-details summary {
    padding-block: 6px;
    font-size: 11px;
  }
}
</style>
