<template>
  <main class="login-page">
    <section class="login-story">
      <div class="story-brand"><brand-mark /><span>CareerMind AI</span></div>
      <div class="story-copy">
        <span class="eyebrow">GROW AT YOUR OWN PACE</span>
        <h1>你的下一站，<br />值得认真准备。</h1>
        <p>
          把模糊的目标，变成清晰的路径。<br />把一次次练习，变成面试时的底气。
        </p>
        <div class="story-path">
          <span>看见方向</span><i></i><span>练习表达</span><i></i
          ><span>积累成长</span>
        </div>
      </div>
      <div class="story-bottom">
        <span>每一步，都算数。</span><span>CAREERMIND / AI</span>
      </div>
      <div class="story-circle" aria-hidden="true"></div>
    </section>
    <section class="login-form-region">
      <div class="login-card">
        <div class="mobile-login-brand"><brand-mark /><b>CareerMind AI</b></div>
        <span class="eyebrow">WELCOME TO YOUR NEXT CHAPTER</span>
        <h2>{{ tab === 'login' ? '欢迎回来' : '开启新的成长旅程' }}</h2>
        <p class="login-description">
          {{
            tab === 'login'
              ? '继续准备，走近你想成为的自己。'
              : '创建账户，留下每一次准备与进步。'
          }}
        </p>
        <el-tabs v-model="tab" class="tabs"
          ><el-tab-pane label="登录账户" name="login"
            ><el-form
              :model="loginForm"
              label-position="top"
              @submit.prevent="handleLogin"
              ><el-form-item label="用户名或邮箱"
                ><el-input
                  v-model="loginForm.username"
                  placeholder="请输入用户名或邮箱"
                  autocomplete="username"
                  aria-label="用户名或邮箱" /></el-form-item
              ><el-form-item label="密码"
                ><el-input
                  v-model="loginForm.password"
                  type="password"
                  show-password
                  placeholder="请输入密码"
                  autocomplete="current-password"
                  aria-label="登录密码" /></el-form-item
              ><el-button
                native-type="submit"
                type="primary"
                size="large"
                :loading="loading"
                class="submit-btn"
                >登录，继续我的准备<el-icon
                  ><ArrowRight /></el-icon></el-button></el-form
          ></el-tab-pane>
          <el-tab-pane label="创建账户" name="register"
            ><el-form
              :model="regForm"
              label-position="top"
              @submit.prevent="handleRegister"
              ><el-form-item label="邮箱"
                ><el-input
                  v-model="regForm.email"
                  type="email"
                  placeholder="请输入邮箱"
                  autocomplete="email"
                  aria-label="注册邮箱" /></el-form-item
              ><el-form-item label="用户名"
                ><el-input
                  v-model="regForm.username"
                  placeholder="为自己起一个名字"
                  autocomplete="username"
                  aria-label="注册用户名" /></el-form-item
              ><el-form-item label="密码"
                ><el-input
                  v-model="regForm.password"
                  type="password"
                  show-password
                  placeholder="至少 6 位"
                  autocomplete="new-password"
                  aria-label="注册密码" /></el-form-item
              ><el-button
                native-type="submit"
                type="primary"
                size="large"
                :loading="loading"
                class="submit-btn"
                >创建我的成长账户<el-icon
                  ><ArrowRight /></el-icon></el-button></el-form></el-tab-pane
        ></el-tabs>
        <p class="login-footnote">职业规划 · 模拟面试 · 个人题库</p>
      </div>
      <span class="login-copyright">CareerMind AI · 成长，自有路径。</span>
    </section>
  </main>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../stores/user'

const router = useRouter()
const userStore = useUserStore()

const tab = ref('login')
const loading = ref(false)

const loginForm = reactive({ username: '', password: '' })
const regForm = reactive({ email: '', username: '', password: '' })

async function handleLogin() {
  if (loading.value) return
  if (!loginForm.username || !loginForm.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    await userStore.login(loginForm)
    ElMessage.success('登录成功')
    router.push('/home')
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    loading.value = false
  }
}

async function handleRegister() {
  if (loading.value) return
  if (!regForm.email || !regForm.username || !regForm.password) {
    ElMessage.warning('请填写完整信息')
    return
  }
  loading.value = true
  try {
    await userStore.register(regForm)
    ElMessage.success('注册成功，欢迎使用')
    router.push('/home')
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100dvh;
  display: grid;
  grid-template-columns: 1fr 1fr;
  padding: 18px;
  background: #f0f2f6;
}
.login-story {
  min-height: calc(100dvh - 36px);
  padding: 36px 44px;
  background: #183f7a;
  color: #e7ecf4;
  border-radius: 22px;
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.story-brand {
  display: flex;
  gap: 12px;
  align-items: center;
  font-size: 18px;
  font-weight: 650;
  letter-spacing: -0.3px;
}
.story-brand :deep(.brand-mark) {
  background: #a9bddf;
  color: #313d52;
}
.story-copy {
  margin: auto 0;
  position: relative;
  z-index: 1;
  padding-block: 60px;
}
.story-copy .eyebrow {
  color: #9eabc2;
  font-size: 9px;
}
.story-copy h1 {
  font-size: clamp(35px, 4vw, 58px);
  line-height: 1.5;
  letter-spacing: -0.05em;
  font-weight: 500;
  margin: 25px 0;
}
.story-copy p {
  color: #acb6c7;
  font-size: 14px;
  line-height: 2;
}
.story-path {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 42px;
  color: #abb9d2;
  font-size: 11px;
}
.story-path i {
  height: 1px;
  background: #65738b;
  width: 24px;
}
.story-bottom {
  display: flex;
  justify-content: space-between;
  font-size: 10px;
  letter-spacing: 0.05em;
  color: #96a0b2;
  z-index: 1;
}
.story-circle {
  position: absolute;
  width: 500px;
  height: 500px;
  border: 1px solid #62749340;
  border-radius: 50%;
  right: -340px;
  top: 12%;
}
.story-circle:after {
  content: '';
  position: absolute;
  inset: -55px;
  border: 1px solid #62749330;
  border-radius: 50%;
}
.login-form-region {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
}
.login-card {
  width: 100%;
  max-width: 360px;
}
.login-card > .eyebrow {
  color: #7c879a;
  font-size: 9px;
}
.login-card h2 {
  font-size: 29px;
  font-weight: 600;
  letter-spacing: -0.04em;
  margin: 16px 0 9px;
}
.login-description {
  font-size: 13px;
  color: var(--muted);
  margin-bottom: 27px;
}
.tabs :deep(.el-tabs__nav-wrap:after) {
  background: #dadee6;
  height: 1px;
}
.tabs :deep(.el-tabs__header) {
  margin-bottom: 28px;
}
.tabs :deep(.el-form-item) {
  margin-bottom: 22px;
}
.submit-btn {
  width: 100%;
  margin-top: 5px;
  gap: 25px;
}
.login-footnote {
  font-size: 11px;
  color: #818b9c;
  text-align: center;
  margin-top: 25px;
  letter-spacing: 0.03em;
}
.login-copyright {
  font-size: 10px;
  color: #959dab;
  margin-top: 60px;
}
.mobile-login-brand {
  display: none;
}
@media (max-width: 767px) {
  .login-page {
    display: block;
    padding: 0;
  }
  .login-story {
    display: none;
  }
  .login-form-region {
    min-height: 100dvh;
    padding: calc(35px + env(safe-area-inset-top, 0px)) 28px 30px;
  }
  .mobile-login-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 50px;
    font-size: 18px;
  }
  .login-card {
    max-width: 400px;
  }
  .login-card h2 {
    font-size: 29px;
  }
  .login-copyright {
    margin-top: 45px;
  }
  .login-description {
    margin-bottom: 28px;
  }
}
</style>
