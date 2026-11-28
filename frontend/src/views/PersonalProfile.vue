<template>
  <div class="personal-profile">
    <page-heading
      eyebrow="A LITTLE MORE ABOUT YOU"
      title="认识更完整的你"
      description="完善个人资料，让你的成长工作台更有自己的样子。"
    />
    <div class="account-grid">
      <aside class="account-summary panel">
        <span class="profile-avatar">{{
          (profile.username || 'C').slice(0, 1).toUpperCase()
        }}</span>
        <h2>{{ profile.username || '我的账户' }}</h2>
        <p>{{ profile.email || '—' }}</p>
        <div class="account-summary-line"></div>
        <el-icon><User /></el-icon
        ><span class="micro-label">专注自己的成长节奏</span>
      </aside>
      <el-card class="profile-card"
        ><template #header>个人资料</template
        ><el-form label-position="top" @submit.prevent="saveProfile"
          ><div class="profile-form-grid">
            <el-form-item label="姓名"
              ><el-input
                v-model="form.full_name"
                placeholder="你的姓名（选填）"
                autocomplete="name" /></el-form-item
            ><el-form-item label="当前级别"
              ><el-input
                v-model="form.current_level"
                placeholder="例如：在校生、初级、资深（选填）"
            /></el-form-item>
          </div>
          <el-form-item label="个人简介"
            ><el-input
              v-model="form.bio"
              type="textarea"
              :rows="4"
              placeholder="简单介绍自己的经历与兴趣（选填）" /></el-form-item
          ><el-form-item label="手机号"
            ><el-input
              v-model="form.phone"
              type="tel"
              placeholder="手机号（选填）"
              autocomplete="tel" /></el-form-item
          ><el-form-item label="头像链接"
            ><el-input v-model="form.avatar_url" placeholder="图片 URL（选填）"
          /></el-form-item>
          <div class="profile-save">
            <el-button
              native-type="submit"
              type="primary"
              :loading="saving"
              size="large"
              >保存资料</el-button
            >
          </div></el-form
        ></el-card
      >
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getProfile, updateProfile } from '../api/user'

const profile = ref({})
const form = ref({
  full_name: '',
  bio: '',
  phone: '',
  avatar_url: '',
  current_level: '',
})
const saving = ref(false)

onMounted(loadProfile)

async function loadProfile() {
  try {
    const data = await getProfile()
    profile.value = data
    form.value = {
      full_name: data.full_name || '',
      bio: data.bio || '',
      phone: data.phone || '',
      avatar_url: data.avatar_url || '',
      current_level: data.current_level || '',
    }
  } catch (e) {
    // 请求拦截器统一展示错误。
  }
}

async function saveProfile() {
  if (saving.value) return
  saving.value = true
  try {
    const updated = await updateProfile(form.value)
    profile.value = { ...profile.value, ...updated }
    ElMessage.success('资料已保存')
  } catch (e) {
    // 请求拦截器统一展示错误。
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.account-grid {
  display: grid;
  grid-template-columns: 255px minmax(0, 1fr);
  gap: 24px;
  max-width: 1000px;
}
.account-summary {
  align-self: start;
  text-align: center;
  padding: 35px 22px;
}
.profile-avatar {
  display: grid;
  place-items: center;
  margin: 0 auto 20px;
  width: 72px;
  height: 72px;
  background: #e8edda;
  color: #628052;
  border-radius: 23px;
  font-size: 30px;
}
.account-summary h2 {
  font-size: 18px;
  font-weight: 550;
  overflow-wrap: anywhere;
}
.account-summary p {
  font-size: 11px;
  color: var(--muted);
  margin-top: 8px;
  overflow-wrap: anywhere;
}
.account-summary-line {
  height: 1px;
  background: var(--line);
  margin: 27px 0;
}
.account-summary > .el-icon {
  color: #8ba17b;
  display: block;
  margin: 0 auto 10px;
}
.account-summary .micro-label {
  font-size: 11px;
}
.profile-form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}
.profile-save {
  padding-top: 16px;
  border-top: 1px solid var(--line);
  display: flex;
  justify-content: flex-end;
}
@media (max-width: 900px) {
  .account-grid {
    grid-template-columns: 1fr;
  }
  .account-summary {
    padding: 25px;
  }
  .account-summary-line,
  .account-summary > .el-icon,
  .account-summary .micro-label {
    display: none;
  }
  .profile-avatar {
    width: 55px;
    height: 55px;
    font-size: 22px;
    border-radius: 18px;
    margin-bottom: 12px;
  }
}
@media (max-width: 767px) {
  .profile-form-grid {
    grid-template-columns: 1fr;
    gap: 0;
  }
  .profile-save .el-button {
    width: 100%;
  }
}
</style>
