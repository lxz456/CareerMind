<template>
  <div class="personal-home">
    <page-heading eyebrow="YOUR PERSONAL SPACE" title="个人主页" description="管理你的个人信息、未来规划和简历。" />
    <section class="identity panel">
      <span class="identity-avatar">{{ initial }}</span>
      <div class="identity-copy"><span class="micro-label">很高兴认识你</span><h2>{{ profile.full_name || userStore.displayName || '我的主页' }}</h2><p>{{ profile.email || userStore.user?.email || '记录现在的自己，也写下想去的方向。' }}</p></div>
      <a href="#my-resumes" class="resume-count"><b>{{ total }}</b>份已上传简历<el-icon><ArrowDown /></el-icon></a>
    </section>
    <el-alert v-if="profileError" class="load-error" title="个人信息加载失败，请重试后再编辑。" type="error" :closable="false" show-icon><el-button link type="primary" @click="loadProfile">重新加载</el-button></el-alert>
    <el-form v-else label-position="top" @submit.prevent="saveProfile" v-loading="profileLoading">
      <section class="profile-section panel">
        <div class="section-top"><span>01</span><div><h2>基本信息</h2><p>账号用于登录，姓名和性别可以随时修改。</p></div></div>
        <div class="profile-grid account-info"><div><span>账号</span><strong>{{ profile.username || userStore.username || '—' }}</strong></div><div><span>登录邮箱</span><strong>{{ profile.email || '—' }}</strong></div></div>
        <div class="profile-grid">
          <el-form-item label="姓名"><el-input v-model="form.full_name" placeholder="怎么称呼你（选填）" :maxlength="100" autocomplete="name" /></el-form-item>
          <el-form-item label="性别"><el-select v-model="form.gender" placeholder="请选择（选填）" clearable aria-label="性别"><el-option label="男" value="male" /><el-option label="女" value="female" /><el-option label="暂不填写" value="unspecified" /></el-select></el-form-item>
        </div>
      </section>
      <section class="profile-section panel">
        <div class="section-top"><span>02</span><div><h2>未来规划</h2><p>写下想发展的方向，以及接下来想完成的事。</p></div></div>
        <el-form-item label="我的规划"><el-input v-model="form.career_goal" type="textarea" :rows="4" :maxlength="255" show-word-limit placeholder="例如：希望成为 AI 产品经理，接下来三个月完善项目作品集，补强用户研究与模型评测能力。" /></el-form-item>
        <div class="save-bar"><span>{{ dirty ? '有修改尚未保存' : '按自己的节奏，慢慢完善。' }}</span><el-button type="primary" native-type="submit" :loading="saving" :disabled="!dirty || profileLoading">保存修改</el-button></div>
      </section>
    </el-form>
    <section id="my-resumes" class="profile-section panel">
      <div class="section-top resumes-heading"><span>03</span><div><h2>我的简历</h2><p>查看之前上传的简历，也可以补充一个新版本。</p></div><el-button type="primary" plain :loading="uploading" @click="fileInput?.click()"><el-icon><Upload /></el-icon>上传简历</el-button><input ref="fileInput" class="file-input" type="file" accept=".pdf,.docx" @change="uploadFile" /></div>
      <p class="upload-hint">支持 PDF、DOCX，单个文件不超过 10 MB。</p>
      <div v-if="resumeError" class="resume-error" role="alert"><p>简历列表加载失败，已保存的简历不会丢失。</p><el-button plain @click="loadResumes">重新加载</el-button></div>
      <div v-else v-loading="resumeLoading" class="resume-list" :aria-busy="resumeLoading">
        <el-empty v-if="!resumeLoading && !resumes.length" description="还没有上传简历，从你的第一份简历开始。" :image-size="70" />
        <article v-for="resume in resumes" :key="resume.id" class="resume-row">
          <span class="file-icon"><el-icon><Document /></el-icon><small>{{ resume.file_type?.toUpperCase() }}</small></span>
          <div class="file-copy"><h3>{{ resume.original_filename }}</h3><p><span>{{ formatDate(resume.created_at) }}</span><el-tag size="small" :type="resume.status === 'failed' ? 'warning' : 'info'">{{ resumeStatus(resume.status) }}</el-tag></p></div>
          <div class="resume-actions"><el-button size="small" plain @click="viewResume(resume)">查看内容</el-button><el-button size="small" type="primary" plain :loading="downloadingId === resume.id" :disabled="Boolean(downloadingId) && downloadingId !== resume.id" @click="downloadFile(resume)">下载原件</el-button></div>
        </article>
        <el-pagination v-if="total > pageSize" small layout="prev, pager, next" :total="total" :page-size="pageSize" v-model:current-page="page" @current-change="loadResumes" />
      </div>
    </section>
    <el-button class="logout-button" type="danger" plain size="large" :disabled="saving || uploading || profileLoading" @click="logout"><el-icon><SwitchButton /></el-icon>退出登录</el-button>
    <el-dialog v-model="previewOpen" :title="previewTitle" width="720px" destroy-on-close><div v-loading="previewLoading" class="resume-preview"><el-alert v-if="previewError" title="简历内容暂时无法加载，请关闭后重试。" type="error" :closable="false" show-icon /><pre v-else-if="previewText">{{ previewText }}</pre><el-empty v-else-if="!previewLoading" description="这份简历暂未提取出文字，可以下载原件查看。" :image-size="65" /></div></el-dialog>
  </div>
</template>
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getProfile, updateProfile } from '../api/user'
import { listResumes, getResume, uploadResume, downloadResume } from '../api/resume'
import { useUserStore } from '../stores/user'
const router = useRouter(), userStore = useUserStore()
const profile = ref({}), form = ref({ full_name: '', gender: '', career_goal: '' })
const baseline = ref(JSON.stringify(form.value)), dirty = computed(() => JSON.stringify(form.value) !== baseline.value)
const initial = computed(() => (profile.value.full_name || userStore.displayName || 'C').slice(0, 1).toUpperCase())
const profileLoading = ref(true), profileError = ref(false), saving = ref(false)
const resumes = ref([]), total = ref(0), resumeLoading = ref(true), resumeError = ref(false)
const page = ref(1), pageSize = 10, fileInput = ref(null), uploading = ref(false), downloadingId = ref('')
const previewOpen = ref(false), previewLoading = ref(false), previewError = ref(false), previewText = ref(''), previewTitle = ref('简历内容')
let previewRequest = 0
function setForm(data) { form.value = { full_name: data.full_name || '', gender: data.gender || '', career_goal: data.career_goal || '' }; baseline.value = JSON.stringify(form.value) }
async function loadProfile() {
  profileLoading.value = true; profileError.value = false
  try { const data = await getProfile(); profile.value = data; setForm(data); if (userStore.isLoggedIn) userStore.setProfile(data) }
  catch { profileError.value = true } finally { profileLoading.value = false }
}
async function saveProfile() {
  if (saving.value || !dirty.value) return
  saving.value = true
  try { const data = await updateProfile({ full_name: form.value.full_name.trim() || null, gender: form.value.gender || null, career_goal: form.value.career_goal.trim() || null }); profile.value = { ...profile.value, ...data }; setForm(profile.value); if (userStore.isLoggedIn) userStore.setProfile(data); ElMessage.success('个人信息已保存') }
  catch { /* The API displays errors and the form keeps edits for retry. */ } finally { saving.value = false }
}
async function loadResumes() {
  resumeLoading.value = true; resumeError.value = false
  try { const data = await listResumes({ limit: pageSize, offset: (page.value - 1) * pageSize }); resumes.value = data.resumes || []; total.value = data.total || 0 }
  catch { resumeError.value = true } finally { resumeLoading.value = false }
}
function formatDate(value) { const date = new Date(value); return !value || Number.isNaN(date.getTime()) ? '上传时间未记录' : date.toLocaleDateString('zh-CN') + ' 上传' }
const resumeStatus = (s) => ({ ready: '已上传', completed: '已分析', processing: '分析中', pending: '处理中', failed: '解析未完成' })[s] || '已保存'
async function uploadFile(event) {
  const file = event.target.files?.[0]; if (!file) return
  if (!/\.(pdf|docx)$/i.test(file.name) || file.size > 10 * 1024 * 1024) { ElMessage.warning('请选择不超过 10 MB 的 PDF 或 DOCX 简历'); event.target.value = ''; return }
  uploading.value = true
  try { const data = await uploadResume(file); page.value = 1; await loadResumes(); if (data.status === 'failed') ElMessage.warning('文件已保存，暂未提取出文字，可以下载原件查看。'); else ElMessage.success('简历已上传') }
  catch { /* The API displays upload errors. */ } finally { uploading.value = false; event.target.value = '' }
}
async function viewResume(resume) {
  const request = ++previewRequest; previewTitle.value = resume.original_filename; previewText.value = ''; previewError.value = false; previewLoading.value = true; previewOpen.value = true
  try { const data = await getResume(resume.id); if (request === previewRequest) previewText.value = data.raw_text || data.parsed_data?.summary || '' }
  catch { if (request === previewRequest) previewError.value = true } finally { if (request === previewRequest) previewLoading.value = false }
}
async function downloadFile(resume) {
  if (downloadingId.value) return
  downloadingId.value = resume.id
  try { const blob = await downloadResume(resume.id), url = URL.createObjectURL(blob), link = document.createElement('a'); link.href = url; link.download = resume.original_filename; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000) }
  catch { /* The API displays download errors. */ } finally { downloadingId.value = '' }
}
function logout() { userStore.logout(); ElMessage.success('已退出登录'); router.replace('/login') }
onMounted(() => Promise.allSettled([loadProfile(), loadResumes()]))
</script>
<style scoped>
.personal-home { max-width:1050px; margin:0 auto; }
.identity { display:flex; align-items:center; gap:20px; padding:28px; margin-bottom:22px; }
.identity-avatar { width:70px; height:70px; flex-shrink:0; display:grid; place-items:center; border-radius:23px; background:var(--soft); color:var(--brand); font-size:27px; font-weight:650; }
.identity-copy { flex:1; min-width:0; }.identity-copy h2 { margin:3px 0 5px; font-size:23px; overflow-wrap:anywhere; }.identity-copy p { color:var(--muted); font-size:12px; overflow-wrap:anywhere; }
.resume-count { display:flex; align-items:center; gap:9px; color:var(--muted); text-decoration:none; font-size:12px; white-space:nowrap; }.resume-count b { font-size:25px; font-weight:600; color:var(--brand); }
.profile-section { padding:26px 28px; margin-bottom:20px; scroll-margin-top:24px; }.section-top { display:flex; align-items:flex-start; gap:11px; margin-bottom:24px; }.section-top > span { font-size:10px; color:var(--brand); background:var(--soft); border-radius:6px; padding:4px 7px; margin-top:2px; }.section-top h2 { font-size:16px; font-weight:650; }.section-top p { color:var(--muted); font-size:12px; margin-top:5px; line-height:1.8; }
.profile-grid { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:20px; }.account-info { background:#f7faff; border-radius:12px; padding:18px; margin-bottom:22px; }.account-info span { display:block; font-size:11px; color:var(--muted); margin-bottom:7px; }.account-info strong { font-size:13px; font-weight:500; overflow-wrap:anywhere; }.profile-grid :deep(.el-form-item) { margin-bottom:0; }.profile-grid :deep(.el-select) { width:100%; }
.save-bar { display:flex; align-items:center; justify-content:space-between; gap:16px; padding-top:18px; margin-top:22px; border-top:1px solid var(--line); }.save-bar > span { color:var(--muted); font-size:11px; }
.resumes-heading { flex-wrap:wrap; align-items:center; margin-bottom:8px; }.resumes-heading > div { flex:1; min-width:180px; }.file-input { display:none; }.upload-hint { color:var(--muted); font-size:11px; margin-bottom:18px; }.resume-list { min-height:96px; }
.resume-row { display:flex; align-items:center; gap:15px; padding:18px 0; border-top:1px solid var(--line); }.file-icon { width:43px; height:49px; border-radius:10px; flex-shrink:0; background:var(--soft); color:var(--brand); display:flex; flex-direction:column; align-items:center; justify-content:center; gap:2px; }.file-icon .el-icon { font-size:19px; }.file-icon small { font-size:8px; }.file-copy { flex:1; min-width:0; }.file-copy h3 { font-size:13px; font-weight:550; overflow-wrap:anywhere; }.file-copy p { display:flex; align-items:center; gap:9px; flex-wrap:wrap; color:var(--muted); font-size:11px; margin-top:8px; }.resume-actions { display:flex; gap:8px; flex-shrink:0; }
.resume-preview { min-height:120px; }.resume-preview pre { white-space:pre-wrap; overflow-wrap:anywhere; font:inherit; font-size:13px; line-height:1.9; max-height:55dvh; overflow-y:auto; }.resume-error { padding:24px 12px; text-align:center; color:var(--muted); font-size:13px; }.resume-error .el-button { margin-top:12px; }.load-error { margin-bottom:20px; }
.logout-button { width:100%; min-height:49px; border-radius:14px; margin:4px 0 10px; --el-button-bg-color:#fff5f4; --el-button-border-color:#efc6c1; --el-button-text-color:#b94e44; }
@media(max-width:767px) {
 .identity { padding:22px 18px; gap:13px; flex-wrap:wrap; }.identity-avatar { width:56px; height:56px; border-radius:18px; font-size:23px; }.identity-copy h2 { font-size:20px; }.resume-count { width:100%; border-top:1px solid var(--line); padding-top:14px; margin-top:3px; }.resume-count b { font-size:20px; }.resume-count .el-icon { margin-left:auto; }
 .profile-section { padding:22px 18px; }.profile-grid { grid-template-columns:minmax(0,1fr); gap:19px; }.account-info { gap:15px; padding:16px; }.save-bar { flex-direction:column; align-items:stretch; gap:10px; }.save-bar .el-button { width:100%; }.resumes-heading > .el-button { margin-left:36px; }.resume-row { flex-wrap:wrap; gap:12px; }.resume-actions { width:100%; padding-left:55px; flex-wrap:wrap; }.resume-actions .el-button { flex:1; min-width:90px; }
}
</style>
