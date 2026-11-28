<template>
  <div class="knowledge">
    <page-heading
      eyebrow="COLLECT. REFLECT. GROW."
      title="把好问题，留给下一次进步"
      description="收藏值得再练的题目，回顾参考答案，慢慢建立自己的知识积累。"
    />
    <el-card class="search-card"
      ><div class="bank-label">
        <el-icon><Collection /></el-icon><span>我的收藏题</span>
      </div>
      <div class="controls">
        <el-input
          v-model="query"
          aria-label="搜索收藏题目"
          placeholder="搜索题目，或者试试描述一个知识点"
          class="q-input"
          clearable
          @keyup.enter="doSearch"
          @clear="doSearch"
          ><template #prefix
            ><el-icon><Search /></el-icon></template
          ><template #append
            ><el-button :loading="loading" @click="doSearch"
              >搜索</el-button
            ></template
          ></el-input
        >
        <div class="bank-filters">
          <el-select
            v-model="category"
            aria-label="题目分类"
            placeholder="全部分类"
            clearable
            ><el-option label="技术题" value="technical" /><el-option
              label="行为题"
              value="behavioral" /></el-select
          ><el-select
            v-model="difficulty"
            aria-label="题目难度"
            placeholder="全部难度"
            clearable
            ><el-option label="简单" value="easy" /><el-option
              label="中等"
              value="medium" /><el-option label="困难" value="hard"
          /></el-select>
        </div></div
    ></el-card>
    <section v-if="searched" class="result-card">
      <div class="section-heading">
        <h2>
          {{
            !searching
              ? `我的收藏（${total}）`
              : `搜索结果（${results.length}）`
          }}
        </h2>
        <span class="micro-label">点击题目，展开参考答案</span>
      </div>
      <el-alert
        v-if="loadError"
        :title="loadError"
        type="error"
        :closable="false"
        show-icon
        class="search-error"
      /><el-empty
        v-if="!results.length && !loading && !loadError"
        :description="
          !searching
            ? '还没有收藏题目，在模拟面试中遇到好问题时，记得收藏。'
            : '没有找到相关题目，试试换个关键词。'
        "
      />
      <div v-loading="loading" class="list">
        <article v-for="(q, i) in results" :key="q.id" class="item-qa">
          <span class="question-index">{{
            String((page - 1) * 20 + i + 1).padStart(2, '0')
          }}</span>
          <div class="question-content">
            <div class="iq-head">
              <el-tag size="small">{{ categoryLabel(q.category) }}</el-tag
              ><el-tag
                size="small"
                :type="
                  q.difficulty === 'hard'
                    ? 'danger'
                    : q.difficulty === 'medium'
                      ? 'warning'
                      : 'info'
                "
                >{{ difficultyLabel(q.difficulty) }}</el-tag
              ><el-button
                link
                class="remove-favorite"
                :loading="removing.has(q.id)"
                @click="unfavorite(q)"
                :aria-label="`取消收藏：${q.question}`"
                ><el-icon><StarFilled /></el-icon
                ><span>取消收藏</span></el-button
              >
            </div>
            <button
              type="button"
              class="question-title"
              @click="openQuestion(q)"
            >
              {{ q.question }}</button
            ><el-button
              link
              type="primary"
              class="view-answer"
              @click="openQuestion(q)"
              >查看答案 <el-icon><ArrowRight /></el-icon
            ></el-button>
          </div>
        </article>
      </div>
      <el-pagination
        v-if="!searching && total > 20"
        v-model:current-page="page"
        :page-size="20"
        :total="total"
        layout="prev, pager, next"
        @current-change="loadContent"
      />
    </section>
    <el-dialog
      v-model="detailVisible"
      title="题目详情"
      width="min(800px, 92vw)"
      @close="detailVersion++"
      ><template v-if="selectedQuestion"
        ><div class="detail-tags">
          <el-tag size="small">{{
            categoryLabel(selectedQuestion.category)
          }}</el-tag
          ><el-tag size="small" type="info">{{
            difficultyLabel(selectedQuestion.difficulty)
          }}</el-tag>
        </div>
        <h3 class="detail-question">{{ selectedQuestion.question }}</h3>
        <div class="answer-heading">
          <el-icon><Reading /></el-icon>参考答案
        </div>
        <div
          class="answer-body"
          v-loading="answerLoading"
          element-loading-text="正在准备参考答案"
        >
          <el-alert
            v-if="answerError"
            :title="answerError"
            type="error"
            :closable="false"
            show-icon
          />
          <div
            v-else-if="questionDetail?.reference_answer"
            class="reference-answer"
          >
            {{ questionDetail.reference_answer }}
          </div>
          <el-skeleton v-else :rows="4" animated /></div></template
      ><template #footer
        ><el-button
          v-if="answerError"
          type="primary"
          :loading="answerLoading"
          @click="openQuestion(selectedQuestion)"
          >重试</el-button
        ><el-button @click="detailVisible = false">关闭</el-button></template
      ></el-dialog
    >
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  searchKnowledge,
  listFavoriteQuestions,
  removeFavoriteQuestion,
  getFavoriteQuestion,
  ensureFavoriteAnswer,
} from '../api/knowledge'

const query = ref('')
const category = ref('')
const difficulty = ref('')
const loading = ref(false)
const loadError = ref('')
const searched = ref(false)
const results = ref([])
const page = ref(1)
const total = ref(0)
const searching = ref(false)
const removing = ref(new Set())
let requestVersion = 0
const detailVisible = ref(false)
const selectedQuestion = ref(null)
const questionDetail = ref(null)
const answerLoading = ref(false)
const answerError = ref('')
let detailVersion = 0
const categoryLabel = (value) =>
  ({ behavioral: 'HR / 行为题', technical: '技术题' })[value] || value
const difficultyLabel = (value) =>
  ({ easy: '简单', medium: '中等', hard: '困难' })[value] || '中等'
const errorText = (error, fallback) =>
  typeof error.response?.data?.detail === 'string'
    ? error.response.data.detail
    : fallback

async function openQuestion(question) {
  if (!question) return
  const version = ++detailVersion
  selectedQuestion.value = question
  questionDetail.value = null
  answerError.value = ''
  answerLoading.value = true
  detailVisible.value = true
  try {
    let detail = await getFavoriteQuestion(question.id)
    if (version !== detailVersion || !detailVisible.value) return
    if (!detail.reference_answer)
      detail = await ensureFavoriteAnswer(question.id)
    if (version !== detailVersion || !detailVisible.value) return
    questionDetail.value = detail
  } catch (error) {
    if (version === detailVersion && detailVisible.value)
      answerError.value = errorText(error, '参考答案暂时不可用，请重试')
  } finally {
    if (version === detailVersion) answerLoading.value = false
  }
}

async function doSearch() {
  page.value = 1
  await loadContent()
}

async function loadContent() {
  const version = ++requestVersion
  const favoritesOnly = !query.value.trim()
  searching.value = !favoritesOnly
  loading.value = true
  loadError.value = ''
  searched.value = true
  try {
    const res = favoritesOnly
      ? await listFavoriteQuestions({
          category: category.value || undefined,
          difficulty: difficulty.value || undefined,
          limit: 20,
          offset: (page.value - 1) * 20,
        })
      : await searchKnowledge({
          type: 'interview',
          query: query.value.trim(),
          category: category.value || null,
          difficulty: difficulty.value || null,
          limit: 20,
        })
    if (version !== requestVersion) return
    results.value = favoritesOnly ? res.questions || [] : res.results || []
    total.value = favoritesOnly ? res.total : results.value.length
  } catch (e) {
    if (version === requestVersion) {
      results.value = []
      loadError.value = errorText(e, '搜索暂时不可用，请稍后重试')
    }
  } finally {
    if (version === requestVersion) loading.value = false
  }
}

async function unfavorite(question) {
  if (removing.value.has(question.id)) return
  removing.value.add(question.id)
  try {
    await removeFavoriteQuestion(question.id)
    if (results.value.length === 1 && page.value > 1) page.value--
    ElMessage.success('已取消收藏')
    if (selectedQuestion.value?.id === question.id) detailVisible.value = false
    await loadContent()
  } catch {
    // 请求拦截器负责提示，保留当前列表。
  } finally {
    removing.value.delete(question.id)
  }
}

watch([category, difficulty], doSearch)
onMounted(loadContent)
</script>

<style scoped>
.bank-label {
  display: flex;
  gap: 8px;
  align-items: center;
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 18px;
}
.bank-label .el-icon {
  color: #67805c;
  font-size: 19px;
}
.controls {
  display: flex;
  gap: 14px;
}
.q-input {
  flex: 1;
  min-width: 0;
}
.bank-filters {
  display: flex;
  gap: 10px;
  width: 250px;
}
.bank-filters > .el-select {
  min-width: 0;
}
.search-error {
  margin-bottom: 16px;
}
.list {
  min-height: 120px;
  display: flex;
  flex-direction: column;
  gap: 13px;
}
.item-qa {
  display: flex;
  gap: 20px;
  background: white;
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 23px 26px;
}
.question-index {
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  color: #aab69f;
  padding-top: 3px;
  letter-spacing: 0.04em;
}
.question-content {
  min-width: 0;
  flex: 1;
}
.iq-head {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  align-items: center;
  margin-bottom: 12px;
}
.remove-favorite {
  margin-left: auto !important;
  font-size: 11px;
  color: #9a9f8c;
  gap: 4px;
}
.remove-favorite:hover {
  color: #9d772a;
}
.question-title {
  display: block;
  width: 100%;
  border: 0;
  background: transparent;
  text-align: left;
  font-size: 15px;
  font-weight: 550;
  color: var(--ink);
  line-height: 1.9;
  cursor: pointer;
  overflow-wrap: anywhere;
}
.question-title:hover {
  color: var(--brand);
}
.view-answer {
  font-size: 12px;
  margin-top: 9px;
  gap: 8px;
}
.detail-tags {
  display: flex;
  gap: 8px;
  margin: 5px 0 18px;
}
.detail-question {
  font-size: 17px;
  font-weight: 600;
  line-height: 1.9;
  margin-bottom: 25px;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.answer-heading {
  display: flex;
  gap: 8px;
  align-items: center;
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 15px;
  padding-top: 20px;
  border-top: 1px solid var(--line);
  color: var(--brand);
}
.answer-body {
  min-height: 150px;
}
.reference-answer {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font-size: 14px;
  line-height: 2;
  max-height: 48vh;
  overflow-y: auto;
  padding: 18px;
  background: #f7f9f4;
  border-radius: 12px;
  color: #4b625b;
}
@media (max-width: 767px) {
  .controls {
    flex-direction: column;
    gap: 12px;
  }
  .bank-filters {
    width: 100%;
  }
  .bank-filters > .el-select {
    flex: 1;
  }
  .bank-label {
    margin-bottom: 15px;
  }
  .item-qa {
    padding: 18px;
    gap: 10px;
  }
  .question-index {
    display: none;
  }
  .question-title {
    font-size: 14px;
  }
  .iq-head {
    gap: 6px;
  }
  .result-card > .section-heading > .micro-label {
    display: none;
  }
  .reference-answer {
    padding: 14px;
    max-height: none;
    font-size: 14px;
  }
  .detail-question {
    font-size: 15px;
  }
  .remove-favorite {
    min-height: 36px;
  }
  .view-answer {
    min-height: 36px;
  }
}
</style>
