<template>
  <div class="result" v-if="result">
    <el-card class="score-card"
      ><div class="score-wrap">
        <el-progress
          type="circle"
          :percentage="scorePct"
          :width="144"
          :stroke-width="8"
          :color="scoreColor"
          ><span class="report-score"
            >{{ result.total_score }}<small>/ 10</small></span
          ></el-progress
        >
        <div class="score-info">
          <span class="eyebrow">A STEP FORWARD</span>
          <h2>每一次复盘，都是下一次的起点。</h2>
          <p>{{ result.overall_assessment }}</p>
          <span class="report-meta"
            >本次已完成 {{ result.feedbacks?.length || 0 }} 轮回答 · 综合评分
            {{ result.total_score }} / 10</span
          >
        </div>
      </div></el-card
    >
    <el-row :gutter="20" class="summary-row"
      ><el-col :xs="24" :sm="12"
        ><el-card class="strengths-card"
          ><template #header>做得好的地方</template
          ><el-empty
            v-if="!result.strengths?.length"
            description="暂无"
            :image-size="40"
          />
          <ul v-else class="list">
            <li v-for="(s, i) in result.strengths" :key="i">{{ s }}</li>
          </ul></el-card
        ></el-col
      ><el-col :xs="24" :sm="12"
        ><el-card class="improvement-card"
          ><template #header>值得继续打磨</template
          ><el-empty
            v-if="!result.areas_to_improve?.length"
            description="暂无"
            :image-size="40"
          />
          <ul v-else class="list">
            <li v-for="(s, i) in result.areas_to_improve" :key="i">{{ s }}</li>
          </ul></el-card
        ></el-col
      ></el-row
    >
    <el-card v-if="result.tips?.length" class="tips-card"
      ><template #header>下一次练习，可以从这里开始</template>
      <ol class="list">
        <li v-for="(t, i) in result.tips" :key="i">{{ t }}</li>
      </ol></el-card
    >
    <div class="section-heading">
      <h2>逐题回看</h2>
      <span class="micro-label">展开题目，查看回答与改进建议</span>
    </div>
    <el-collapse class="detail-collapse"
      ><el-collapse-item
        v-for="(fb, i) in result.feedbacks || []"
        :key="fb.question_id || i"
        :title="feedbackTitle(fb, i)"
        ><favorite-question-button
          v-if="sessionId && fb.question_id"
          :session-id="sessionId"
          :question-id="fb.question_id"
          v-model="fb.is_favorited"
        />
        <p class="fb-q"><b>题目</b>{{ fb.question }}</p>
        <p class="fb-a"><b>你的回答</b>{{ fb.answer }}</p>
        <p class="fb-c"><b>总体反馈</b>{{ fb.comments }}</p>
        <div v-if="fb.strengths?.length" class="fb-sec">
          <span class="chip" v-for="(s, j) in fb.strengths" :key="j">{{
            s
          }}</span>
        </div>
        <div v-if="fb.improvements?.length" class="fb-sec">
          <span class="chip warn" v-for="(s, j) in fb.improvements" :key="j">{{
            s
          }}</span>
        </div>
        <div v-if="fb.model_answer" class="fb-model">
          <b>参考回答</b>
          <p>{{ fb.model_answer }}</p>
        </div></el-collapse-item
      ></el-collapse
    >
    <div class="actions">
      <el-button type="primary" size="large" @click="$router.push('/interview')"
        >再练一次<el-icon><ArrowRight /></el-icon></el-button
      ><el-button size="large" @click="$router.push('/home')"
        >返回首页</el-button
      >
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import FavoriteQuestionButton from './FavoriteQuestionButton.vue'

const props = defineProps({
  result: { type: Object, default: null },
  sessionId: { type: String, default: '' },
})

const scorePct = computed(() =>
  Math.round((props.result?.total_score || 0) * 10),
)
const scoreColor = computed(() => {
  const s = props.result?.total_score || 0
  if (s >= 8) return '#638963'
  if (s >= 6) return '#167467'
  if (s >= 4) return '#aa853d'
  return '#bd6157'
})

const feedbackTitle = (feedback, index) => {
  const questionNumber = feedback.question_number || index + 1
  const suffix = feedback.is_follow_up ? '追问' : ''
  return `第 ${questionNumber} 题${suffix} · ${feedback.score} 分`
}
</script>

<style scoped>
.result {
  max-width: 1040px;
  margin: 0 auto;
}
.score-card {
  margin-bottom: 24px;
  background: #fdfefb;
}
.score-wrap {
  display: flex;
  align-items: center;
  gap: 30px;
  padding: 12px;
}
.score-wrap > .el-progress {
  flex-shrink: 0;
}
.report-score {
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 4px;
  color: var(--ink);
  font-size: 40px;
  letter-spacing: -0.05em;
  font-weight: 550;
}
.report-score small {
  font-size: 12px;
  letter-spacing: 0;
  color: #92a082;
  font-weight: 400;
}
.score-info h2 {
  font-size: 21px;
  font-weight: 550;
  margin-bottom: 12px;
  line-height: 1.6;
}
.score-info p {
  font-size: 13px;
  color: var(--muted);
  line-height: 1.9;
}
.report-meta {
  display: block;
  font-size: 10px;
  color: #8da07a;
  margin-top: 15px;
}
.summary-row {
  row-gap: 16px;
  margin-bottom: 20px;
}
.summary-row .el-card {
  height: 100%;
}
.strengths-card :deep(.el-card__header) {
  color: #638258;
  background: #f6f9f0;
}
.improvement-card :deep(.el-card__header) {
  color: #9a7e46;
  background: #fbf8ef;
}
.list {
  padding-left: 18px;
  font-size: 13px;
  line-height: 2;
  color: var(--muted);
}
.list li + li {
  margin-top: 6px;
}
.tips-card {
  margin-bottom: 26px;
}
.detail-collapse {
  margin-bottom: 25px;
}
.fb-q,
.fb-a,
.fb-c {
  font-size: 13px;
  line-height: 1.9;
  margin: 18px 0;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.fb-q b,
.fb-a b,
.fb-c b {
  display: block;
  font-size: 11px;
  color: #839476;
  margin-bottom: 6px;
}
.fb-q {
  font-size: 15px;
  font-weight: 550;
}
.chip {
  display: inline-block;
  color: #678455;
  background: #eef4e7;
  border-radius: 8px;
  padding: 6px 10px;
  margin: 0 6px 7px 0;
  font-size: 11px;
  line-height: 1.8;
  overflow-wrap: anywhere;
}
.chip.warn {
  color: #a08347;
  background: #faf4e6;
}
.fb-model {
  background: #f5f8ef;
  padding: 20px;
  border-radius: 12px;
  margin-top: 18px;
  font-size: 13px;
  line-height: 2;
}
.fb-model b {
  font-size: 12px;
  color: var(--brand);
  font-weight: 600;
}
.fb-model p {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  margin-top: 10px;
}
.actions {
  display: flex;
  gap: 12px;
  justify-content: center;
}
.actions .el-button {
  gap: 20px;
}
@media (max-width: 767px) {
  .score-wrap {
    flex-direction: column;
    gap: 22px;
    padding: 10px 0 5px;
    text-align: center;
  }
  .score-info h2 {
    font-size: 18px;
  }
  .score-info p {
    font-size: 12px;
    text-align: left;
  }
  .report-meta {
    font-size: 10px;
  }
  .summary-row :deep(.el-card__header) {
    padding: 17px;
  }
  .section-heading > .micro-label {
    display: none;
  }
  .fb-model {
    padding: 15px;
  }
  .actions {
    display: grid;
    grid-template-columns: 1fr 1fr;
  }
  .actions .el-button {
    padding-inline: 12px;
    gap: 8px;
  }
}
</style>
