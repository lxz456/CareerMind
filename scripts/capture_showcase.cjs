/** Capture the real built UI using only synthetic, public demonstration data.
 * Start `npm run preview -- --host 127.0.0.1 --port 4186` in frontend first.
 * Run: node scripts/capture_showcase.cjs [path-to-playwright-module]
 * Dependencies and fixture traffic are isolated from real accounts/backends.
 */
const { chromium } = require(process.argv[2] || 'playwright')
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const root = path.resolve(__dirname, '..')
const dest = path.join(root, '.github/assets/screenshots')
const base = process.env.SHOWCASE_URL || 'http://127.0.0.1:4186'
fs.mkdirSync(dest, { recursive: true })

const questions = [
  { id: 'q1', question: '你会如何判断一个 AI 面试评分是否合理？', category: 'technical', difficulty: 'medium', topic: 'AI 效果评估', is_favorited: true },
  { id: 'q2', question: '模型响应较慢时，你会如何设计用户的等待体验？', category: 'behavioral', difficulty: 'medium', topic: '体验设计', is_favorited: true },
  { id: 'q3', question: '如何为 AI 产品建立一组可重复使用的评测样本？', category: 'technical', difficulty: 'hard', topic: '评测集', is_favorited: true },
  { id: 'q4', question: '你会如何确定首期产品的功能优先级？', category: 'behavioral', difficulty: 'easy', topic: '需求分析', is_favorited: true }
]
const reference = '先明确评分要服务什么场景，并把标准拆成相关性、准确性、完整性与表达结构等可观察维度。\n\n再整理不同质量的回答，由人工依据同一标准标注，与模型评分逐条对照，记录高估、低估及依据不足的情况。\n\n修改评分提示词后，使用未参与调试的样本复测，并结合用户复盘反馈持续校准。'
const feedback = { question_id: 'base1', question_number: 1, question: questions[0].question,
  category: 'technical', difficulty: 'medium', answer: '我会先确定评分标准，再人工给样本判档，与模型的评分和理由逐条对照。修改后用留出的样本复测。',
  score: 6, strengths: ['先明确标准，再比较模型与人工结果', '知道使用留出样本进行复测'],
  improvements: ['补充评分标准的具体维度', '说明不同误判类型的处理方式'],
  model_answer: reference, comments: '验证思路比较完整，可以继续把评分标准与误判归因说得更具体。', is_favorited: true }
const followup = { ...feedback, question_id: 'follow1', parent_question_id: 'base1', is_follow_up: true,
  question: '你提到“评分标准”，具体会包含哪些可观察的维度？', answer: '我会先检查是否切题，再看事实准确性、关键要点覆盖，以及表达是否有清晰结构。', score: 8,
  strengths: ['将标准转成了可观察的维度'], improvements: ['可补充每个维度的判档示例'] }
const report = { total_score: 7, overall_assessment: '能够围绕用户问题组织方案，也具备基本的 AI 效果验证思路。接下来可以用更具体的指标和案例，让回答更有依据。',
  strengths: ['能够抓住问题的核心', '具备需求分析与验证意识'], areas_to_improve: ['把评估维度落实到具体判档标准', '补充指标定义与方案取舍'],
  tips: ['先给结论，再解释依据与验证方法', '将改进建议带入下一轮练习'], feedbacks: [feedback, followup, { ...feedback, question_id: 'base2', question_number: 2, question: questions[1].question, score: 7 }] }
const active = { session_id: 'showcase', interview_type: 'mixed', difficulty_mode: 'adaptive', initial_difficulty: 'medium', status: 'in_progress',
  current_question: { question_id: 'follow1', question_number: 1, question: followup.question, category: 'technical', difficulty: 'medium', is_follow_up: true, parent_question_id: 'base1', is_favorited: false },
  current_question_index: 0, total_questions: 5, answered_count: 1, last_feedback: feedback }
const skills = {
  metric_version: 'skill_coverage_v1',
  skill_assessments: [
    { skill: '需求分析', current_level: 4, required_level: 4, priority: 'high', status: 'covered' },
    { skill: 'PRD 与原型设计', current_level: 3, required_level: 4, priority: 'high', status: 'partial' },
    { skill: 'AI 效果评估', current_level: 2, required_level: 4, priority: 'high', status: 'partial' },
    { skill: '数据分析', current_level: 2, required_level: 3, priority: 'medium', status: 'partial' },
    { skill: 'Agent 工作流设计', current_level: 3, required_level: 3, priority: 'medium', status: 'covered' },
    { skill: '跨团队沟通', current_level: null, required_level: 3, priority: 'medium', status: 'unconfirmed' }
  ], recommendation: '优先练习产品方案与效果评估，用一份可验证的项目复盘串联需求、实现和结果；跨团队沟通可补充具体案例后再评估。'
}
const jobs = [
  { title: 'AI 产品经理实习生', company: '示例智能科技', score: .93, reason: '关注需求分析、AI 产品设计与效果验证，和目标方向一致。' },
  { title: '智能应用产品实习生', company: '示例数字研究院', score: .88, reason: '面向智能应用的场景探索与交互设计，适合积累产品方案经验。' },
  { title: 'Agent 产品实习生', company: '示例创新实验室', score: .84, reason: '关注 Agent 工作流与工具接入，可结合现有项目补齐评估实践。' }
].map((item, i) => ({ ...item, recruit_type: 'intern', source_url: `https://example.com/jobs/${i + 1}`, requirements: ['需求分析', '产品方案', '效果评估'], data_as_of: '2026-11-28T08:00:00Z', availability_label: '演示岗位数据' }))
const plan = { target_position: 'AI 产品经理', recruit_type: 'intern', resume_result: { name: '成长体验者', skills: ['需求分析', '产品设计', 'Python', 'Agent 工作流'],
  overall_assessment: '具备需求分析与 AI 应用开发的实践基础。建议进一步积累效果评估、数据分析和产品方案验证经验，将项目过程整理成可复盘的产出。' },
  job_result: { jobs }, skill_gap_result: skills, career_plan_result: { overview: '围绕产品方案与 AI 效果评估，用三个月形成从需求分析到验证复盘的完整作品。', total_months: 3,
    key_milestones: ['梳理核心用户任务与功能优先级', '完成可复用的效果评估样本', '形成完整项目复盘与面试表达'],
    plan: [
      { month: 1, theme: '需求分析与产品方案', expected_outcome: '完成一份带验收标准的产品方案', tasks: [{ title: '围绕求职场景梳理用户任务', estimated_hours: 8, description: '明确任务目标、主流程与异常状态，再确定首期功能范围。', project_idea: '输出需求优先级表与核心流程图', resources: [{ name: '产品方案与原型练习', url: 'https://example.com/learning/product', type: 'article' }] }] },
      { month: 2, theme: 'AI 效果评估与归因', expected_outcome: '建立可重复验证的评测集', tasks: [{ title: '整理不同质量的回答样本并标注', estimated_hours: 10, description: '依据同一标准比较人工与模型结果，记录误判原因并用留出样本复测。', project_idea: '完成一轮评分策略优化与复测记录', resources: [] }] },
      { month: 3, theme: '项目复盘与面试表达', expected_outcome: '形成一份可展示的项目作品', tasks: [{ title: '串联问题、决策、实现与验证结果', estimated_hours: 6, description: '将项目关键取舍整理为可讲述的案例，再通过模拟面试检验表达。', resources: [] }] }
    ] } }

async function fixture(context) {
  await context.addInitScript(() => { localStorage.setItem('careermind_token', 'showcase-preview-only'); localStorage.setItem('careermind_user', JSON.stringify({ id: 'showcase', username: '成长体验者' })) })
  await context.route('**/api/v1/**', async route => {
    const request = route.request(), p = new URL(request.url()).pathname
    if (p.endsWith('/users/me')) return route.fulfill({ json: { id: 'showcase', username: '成长体验者', email: 'demo@example.com', full_name: '成长体验者', gender: 'unspecified', career_goal: '希望从事 AI 产品工作，用三个月完善项目作品集，补强用户研究与模型评测能力。' } })
    if (p === '/api/v1/resume') return route.fulfill({ json: { resumes: [{ id: 'resume-demo', original_filename: '我的产品简历.pdf', file_type: 'pdf', status: 'ready', created_at: '2026-11-30T08:00:00Z' }], total: 1 } })
    if (p.endsWith('/knowledge/favorites')) return route.fulfill({ json: { questions, total: questions.length } })
    if (/\/knowledge\/favorites\/q\d/.test(p)) return route.fulfill({ json: { ...questions[0], reference_answer: reference, answer_source: 'interview' } })
    if (p.endsWith('/knowledge/search')) return route.fulfill({ json: { results: [questions[0]] } })
    if (p.endsWith('/interview/sessions')) return route.fulfill({ json: { sessions: [
      { session_id: 'showcase', title: '混合面试 · AI 产品经理', type: 'mixed', difficulty_mode: 'adaptive', initial_difficulty: 'medium', status: 'in_progress', created_at: '2026-11-28T09:30:00' },
      { session_id: 'completed', title: '技术面试 · AI 产品经理', type: 'technical', difficulty_mode: 'fixed', initial_difficulty: 'medium', status: 'completed', created_at: '2026-11-27T16:00:00' }
    ], total: 2 } })
    if (p.endsWith('/workflow/plans')) return route.fulfill({ json: { plans: [{ run_id: 'ready', target_position: 'AI 产品经理', recruit_type: 'intern', status: 'completed', created_at: '2026-11-28T08:00:00' }] } })
    if (p.endsWith('/feedback')) return route.fulfill({ json: p.includes('/completed/') ? { ...active, session_id: 'completed', status: 'completed', result: report } : active })
    if (p.endsWith('/status')) return route.fulfill({ json: { status: 'completed', progress: 100, current_step: 'completed' } })
    if (p.endsWith('/result')) return route.fulfill({ json: plan })
    throw new Error('Unexpected showcase API request: ' + request.method() + ' ' + p)
  })
}

;(async () => {
  const browser = await chromium.launch({ headless: true,
    ...(process.env.SHOWCASE_BROWSER ? { channel: process.env.SHOWCASE_BROWSER } : {}) })
  const checks = [], errors = []
  try {
    for (const [device, width, height] of [['desktop', 1440, 1000], ['mobile', 390, 844]]) {
      const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 })
      await fixture(context)
      const page = await context.newPage()
      page.on('pageerror', error => errors.push(error.message))
      async function capture(name, route, ready) {
        await page.goto(base + route)
        await page.locator(ready || 'h1').first().waitFor()
        await page.evaluate(() => document.fonts.ready)
        const bounds = await page.evaluate(() => ({ w: document.documentElement.scrollWidth, viewport: innerWidth }))
        assert(bounds.w <= bounds.viewport + 1, name + ': horizontal overflow')
        await page.screenshot({ path: path.join(dest, `${device}-${name}.png`), fullPage: device === 'desktop' && name === 'home', animations: 'disabled' })
        checks.push({ device, name, width, height })
      }
      await capture('home', '/home')
      await capture('planning', '/planning')
      await capture('planning-result', '/planning?run_id=ready', '.coverage-overview')
      if (device === 'desktop') {
        await page.locator('.coverage-overview').evaluate(el => el.closest('.el-collapse-item').scrollIntoView({ block: 'start' }))
        await page.evaluate(() => scrollBy(0, -20))
        await page.screenshot({ path: path.join(dest, 'desktop-skill-coverage.png'), animations: 'disabled' })
        await page.locator('.plan-overview').scrollIntoViewIfNeeded()
        await page.screenshot({ path: path.join(dest, 'desktop-learning-plan.png'), animations: 'disabled' })
      }
      await capture('interview', '/interview')
      await page.getByRole('textbox', { name: '目标岗位', exact: true }).fill('AI 产品经理')
      await page.getByRole('button', { name: '开始我的模拟面试', exact: true }).click()
      await page.getByRole('dialog').getByRole('button', { name: /自适应挑战/ }).click()
      await page.getByRole('dialog').waitFor()
      await page.screenshot({ path: path.join(dest, `${device}-practice-mode.png`), animations: 'disabled' })
      await capture('session', '/interview/showcase', '#interview-answer')
      await capture('report', '/interview/completed/result', '.score-card')
      await capture('questions', '/knowledge', '.question-title')
      await page.locator('.question-title').first().click()
      await page.getByRole('dialog').locator('.reference-answer').waitFor()
      await page.screenshot({ path: path.join(dest, `${device}-reference-answer.png`), animations: 'disabled' })
      await capture('history', '/profile', '.history-meta')
      await capture('personal-home', '/personal-profile', '.resume-row')
      await context.close()
    }
    assert.deepEqual(errors, [])
    fs.writeFileSync(path.join(dest, 'capture.json'), JSON.stringify({ syntheticData: true, checks, errors }, null, 2))
    console.log(JSON.stringify({ screenshots: fs.readdirSync(dest).filter(name => name.endsWith('.png')).length, checkedPages: checks.length, errors }, null, 2))
  } finally { await browser.close() }
})().catch(error => { console.error(error.stack); process.exit(1) })
