<template>
  <section class="skill-coverage">
    <template v-if="coverage.rows.length">
      <div class="coverage-overview">
        <el-progress
          type="dashboard"
          :percentage="coverage.percentage ?? 0"
          :width="128"
          :stroke-width="8"
          :color="hasAssessment ? '#638963' : '#b9c3af'"
        >
          <span
            v-if="hasAssessment && coverage.percentage !== null"
            class="coverage-number"
            >{{ coverage.percentage }}<small>%</small></span
          >
          <span v-else class="coverage-pending">待确认</span>
        </el-progress>
        <div class="coverage-copy">
          <span class="eyebrow">SKILLS, WITH A CLEARER PICTURE</span>
          <h3>岗位技能覆盖度</h3>
          <p>根据技能等级逐项计算，让数字与下面的进度保持一致。</p>
          <div class="coverage-counts">
            <span
              ><b>{{ coverage.summary.covered }}</b> 项已覆盖</span
            ><span
              ><b>{{ coverage.summary.partial }}</b> 项待提升</span
            ><span
              ><b>{{ coverage.summary.unconfirmed }}</b> 项待确认</span
            >
          </div>
          <details class="coverage-method">
            <summary>覆盖度怎么计算？</summary>
            <p>
              每项按「当前评估等级 ÷ 岗位要求等级」计算，最高计
              100%，再对全部技能取平均。待确认项暂不计入已覆盖部分，不代表没有掌握；岗位要求等级缺失时暂不展示总体百分比。
            </p>
          </details>
        </div>
      </div>
      <div class="coverage-toolbar">
        <div class="coverage-filters" role="group" aria-label="技能状态筛选">
          <button
            v-for="item in filters"
            :key="item.value"
            type="button"
            :class="{ active: filter === item.value }"
            :aria-pressed="filter === item.value"
            @click="filter = item.value"
          >
            {{ item.label }}
            <span>{{
              item.value === 'all'
                ? coverage.summary.total
                : coverage.summary[item.value]
            }}</span>
          </button>
        </div>
        <div class="coverage-legend">
          <span><i class="legend-covered"></i>已覆盖部分</span
          ><span><i class="legend-partial"></i>已确认差距</span
          ><span><i class="legend-unknown"></i>待确认</span>
        </div>
      </div>
      <div class="coverage-skills">
        <article
          v-for="row in visibleRows"
          :key="row.skill"
          class="coverage-skill"
          :data-status="row.status"
        >
          <div class="skill-caption">
            <h4>{{ row.skill }}</h4>
            <span class="skill-state" :class="row.status">{{
              statusLabel(row)
            }}</span>
          </div>
          <div
            class="skill-track"
            :class="{ unconfirmed: row.status === 'unconfirmed' }"
            :aria-label="`${row.skill}：${statusLabel(row)}`"
          >
            <span
              v-if="row.status !== 'unconfirmed'"
              class="skill-covered"
              :style="{ width: row.coverage + '%' }"
            ></span
            ><span
              v-if="row.status === 'partial'"
              class="skill-missing"
              :style="{ width: 100 - row.coverage + '%' }"
            ></span>
          </div>
          <div class="skill-levels">
            <span>{{
              row.current_level === null
                ? '当前水平待确认'
                : `当前评估 ${row.current_level}/5`
            }}</span
            ><span>{{
              row.required_level === null
                ? '岗位要求待确认'
                : `岗位要求 ${row.required_level}/5`
            }}</span>
          </div>
        </article>
      </div>
      <el-empty
        v-if="!visibleRows.length"
        description="当前分类暂无技能项"
        :image-size="55"
      />
      <p v-if="coverage.summary.unconfirmed" class="confirmation-note">
        <el-icon><InfoFilled /></el-icon
        ><span
          >{{
            coverage.summary.unconfirmed
          }}
          项技能暂缺充分依据。可以补充项目经历，或通过一次小型实践确认水平。</span
        >
      </p>
      <div v-if="priorities.length" class="coverage-priorities">
        <h4>先补齐这些已确认的差距</h4>
        <div>
          <span v-for="row in priorities" :key="row.skill"
            ><b>{{ row.skill }}</b
            ><el-tag
              size="small"
              :type="row.priority === 'high' ? 'warning' : 'info'"
              >{{ priorityLabel(row.priority) }}优先级</el-tag
            ><small
              >{{ row.current_level }}/5 → {{ row.required_level }}/5</small
            ></span
          >
        </div>
      </div>
      <div v-if="data.recommendation" class="coverage-recommendation">
        <h4>提升建议</h4>
        <p>{{ data.recommendation }}</p>
      </div>
    </template>
    <el-empty
      v-else
      description="岗位要求不足，暂时无法生成技能差距"
      :image-size="60"
    />
  </section>
</template>
<script setup>
import { computed, ref } from 'vue'
import { skillCoverage } from '../utils/skillCoverage'
const props = defineProps({ data: { type: Object, default: () => ({}) } })
const coverage = computed(() => skillCoverage(props.data))
const hasAssessment = computed(
  () => coverage.value.summary.covered + coverage.value.summary.partial > 0,
)
const filter = ref('all')
const filters = [
  { value: 'all', label: '全部' },
  { value: 'partial', label: '待提升' },
  { value: 'unconfirmed', label: '待确认' },
  { value: 'covered', label: '已覆盖' },
]
const visibleRows = computed(() =>
  coverage.value.rows.filter(
    (row) => filter.value === 'all' || row.status === filter.value,
  ),
)
const priorities = computed(() =>
  coverage.value.rows
    .filter((row) => row.status === 'partial')
    .sort(
      (a, b) =>
        (({ high: 0, medium: 1, low: 2 })[a.priority] ?? 1) -
          ({ high: 0, medium: 1, low: 2 }[b.priority] ?? 1) ||
        a.coverage - b.coverage,
    )
    .slice(0, 6),
)
const priorityLabel = (value) =>
  ({ high: '高', medium: '中', low: '低' })[value] || '中'
const statusLabel = (row) =>
  row.status === 'unconfirmed'
    ? '待确认'
    : row.status === 'covered'
      ? '已覆盖'
      : `待提升 ${row.required_level - row.current_level} 级`
</script>
<style scoped>
.coverage-overview {
  display: flex;
  align-items: center;
  gap: 28px;
  background: #f5f8ef;
  padding: 24px;
  border-radius: 14px;
  margin: 5px 0 24px;
}
.coverage-overview > .el-progress {
  flex-shrink: 0;
}
.coverage-number {
  color: var(--ink);
  font-size: 34px;
  font-weight: 550;
  letter-spacing: -0.04em;
}
.coverage-number small {
  font-size: 14px;
  margin-left: 2px;
  font-weight: 400;
}
.coverage-pending {
  color: #8e9d81;
  font-size: 17px;
}
.coverage-copy {
  min-width: 0;
  flex: 1;
}
.coverage-copy .eyebrow {
  font-size: 8px;
  color: #8c9f7c;
  margin-bottom: 8px;
}
.coverage-copy h3 {
  font-size: 17px;
  font-weight: 600;
}
.coverage-copy > p {
  color: var(--muted);
  font-size: 12px;
  margin-top: 8px;
  line-height: 1.8;
}
.coverage-counts {
  display: flex;
  flex-wrap: wrap;
  gap: 19px;
  margin-top: 14px;
  color: #7d8c71;
  font-size: 11px;
}
.coverage-counts b {
  color: #56754c;
  font-size: 16px;
  font-weight: 550;
  margin-right: 3px;
}
.coverage-method {
  font-size: 11px;
  color: #8c9a7e;
  margin-top: 13px;
}
.coverage-method summary {
  cursor: pointer;
  width: fit-content;
  padding: 3px 0;
}
.coverage-method p {
  max-width: 650px;
  line-height: 1.9;
  margin-top: 9px;
}
.coverage-toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 15px;
  margin-bottom: 25px;
}
.coverage-filters {
  display: flex;
  gap: 7px;
  flex-wrap: wrap;
}
.coverage-filters button {
  border: 1px solid transparent;
  background: #f3f6ee;
  color: #7a8c6d;
  font-size: 11px;
  padding: 7px 10px;
  border-radius: 8px;
  min-height: 34px;
}
.coverage-filters button.active {
  background: #e8f0dd;
  border-color: #c9d8b9;
  color: #426b3d;
}
.coverage-filters span {
  font-size: 10px;
  margin-left: 4px;
  opacity: 0.7;
}
.coverage-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  color: #8b9b7e;
  font-size: 10px;
}
.coverage-legend > span {
  display: flex;
  align-items: center;
  gap: 5px;
}
.coverage-legend i {
  width: 13px;
  height: 5px;
  border-radius: 4px;
}
.legend-covered {
  background: #698e69;
}
.legend-partial {
  background: #d9bc79;
}
.legend-unknown {
  background: #e3e8dc;
}
.coverage-skills {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 26px 32px;
}
.coverage-skill {
  min-width: 0;
}
.skill-caption {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 12px;
}
.skill-caption h4 {
  font-size: 12px;
  font-weight: 550;
  overflow-wrap: anywhere;
}
.skill-state {
  white-space: nowrap;
  font-size: 10px;
}
.skill-state.covered {
  color: #69875a;
}
.skill-state.partial {
  color: #a68a4b;
}
.skill-state.unconfirmed {
  color: #929c88;
}
.skill-track {
  height: 8px;
  border-radius: 8px;
  overflow: hidden;
  background: #e8ede1;
  display: flex;
}
.skill-track.unconfirmed {
  background: repeating-linear-gradient(
    135deg,
    #e9ede3 0,
    #e9ede3 5px,
    #f4f6f0 5px,
    #f4f6f0 10px
  );
}
.skill-covered {
  background: #698e69;
}
.skill-missing {
  background: #d9bc79;
}
.skill-levels {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  color: #8e9c81;
  font-size: 10px;
  margin-top: 8px;
}
.confirmation-note {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  background: #f7f8f4;
  border: 1px dashed #dce3d3;
  border-radius: 11px;
  padding: 14px 16px;
  color: #849478;
  font-size: 11px;
  line-height: 1.9;
  margin-top: 28px;
}
.confirmation-note > .el-icon {
  flex-shrink: 0;
  margin-top: 4px;
}
.coverage-priorities {
  border-top: 1px solid var(--line);
  margin-top: 25px;
  padding-top: 22px;
}
.coverage-priorities h4,
.coverage-recommendation h4 {
  font-size: 13px;
  margin-bottom: 14px;
}
.coverage-priorities > div {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 24px;
}
.coverage-priorities > div > span {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: 11px;
}
.coverage-priorities b {
  font-weight: 500;
}
.coverage-priorities small {
  font-size: 10px;
  color: #8d9d7e;
}
.coverage-recommendation {
  margin-top: 24px;
  padding: 20px;
  border-radius: 12px;
  background: #f5f8ef;
}
.coverage-recommendation p {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  line-height: 1.9;
  font-size: 13px;
  color: var(--muted);
}
@media (max-width: 767px) {
  .coverage-overview {
    flex-direction: column;
    padding: 20px 16px;
    gap: 5px;
    text-align: center;
  }
  .coverage-copy .eyebrow {
    display: none;
  }
  .coverage-copy > p {
    font-size: 11px;
  }
  .coverage-counts {
    justify-content: center;
    gap: 15px;
  }
  .coverage-method summary {
    margin: 0 auto;
  }
  .coverage-method p {
    text-align: left;
  }
  .coverage-skills,
  .coverage-priorities > div {
    grid-template-columns: 1fr;
  }
  .coverage-toolbar {
    gap: 14px;
  }
  .coverage-filters {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    width: 100%;
    gap: 5px;
  }
  .coverage-filters button {
    padding: 8px 5px;
    font-size: 11px;
    min-height: 40px;
  }
  .coverage-filters span {
    margin-left: 2px;
  }
  .coverage-legend {
    font-size: 10px;
  }
  .coverage-skills {
    gap: 24px;
  }
  .skill-caption h4 {
    font-size: 13px;
  }
  .skill-levels {
    font-size: 10px;
  }
  .coverage-recommendation {
    padding: 15px;
  }
  .coverage-recommendation p {
    font-size: 12px;
  }
  .confirmation-note {
    padding: 13px;
    font-size: 11px;
  }
}
</style>
