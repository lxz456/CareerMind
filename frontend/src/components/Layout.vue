<template>
  <div class="app-shell">
    <a href="#main-content" class="skip-link">跳转到主要内容</a>
    <aside class="sidebar">
      <router-link to="/home" class="brand"
        ><brand-mark /><span
          >CareerMind<span class="brand-suffix">AI 职业成长</span></span
        ></router-link
      >
      <div class="nav-caption">我的工作台</div>
      <nav class="desktop-nav" aria-label="主导航">
        <router-link
          v-for="item in navigation"
          :key="item.path"
          :to="item.path"
          :class="{ selected: isActive(item.path) }"
        >
          <el-icon><component :is="item.icon" /></el-icon
          ><span>{{ item.label }}</span
          ><span v-if="isActive(item.path)" class="nav-dot"></span>
        </router-link>
      </nav>
      <div class="sidebar-bottom">
        <div class="side-note">
          <span class="note-symbol">↗</span><b>成长，自有路径。</b>
          <p>找到方向，持续练习。<br />让下一次表现更从容。</p>
        </div>
        <button class="side-user" @click="router.push('/personal-profile')">
          <span class="avatar">{{ initial }}</span
          ><span
            ><b>{{ userStore.displayName }}</b
            ><small>个人主页</small></span
          ><el-icon><ArrowRight /></el-icon>
        </button>
      </div>
    </aside>
    <div class="workspace">
      <header class="topbar">
        <router-link
          to="/home"
          class="mobile-brand"
          aria-label="CareerMind 首页"
          ><brand-mark /><span>CareerMind</span></router-link
        >
        <div class="breadcrumb">
          <span>我的工作台</span><span>/</span><b>{{ route.meta.title }}</b>
        </div>
        <div class="topbar-right">
          <span class="today">{{ dateLabel }}</span
          ><span class="topbar-divider"></span>
          <el-dropdown @command="handleCommand" trigger="click">
            <button class="account-button" aria-label="打开个人主页菜单">
              <span class="avatar">{{ initial }}</span
              ><span class="account-name">{{ userStore.displayName }}</span
              ><el-icon><ArrowDown /></el-icon>
            </button>
            <template #dropdown
              ><el-dropdown-menu
                ><el-dropdown-item command="profile">个人主页</el-dropdown-item
                ></el-dropdown-menu
              ></template
            >
          </el-dropdown>
        </div>
      </header>
      <main id="main-content" class="main-content" tabindex="-1">
        <router-view />
      </main>
      <footer class="workspace-footer">
        <span>CareerMind AI</span><span>一步一步，走近理想的自己。</span>
      </footer>
    </div>
  </div>
  <Teleport to="body">
    <nav class="mobile-nav" aria-label="手机主导航">
      <router-link
        v-for="item in navigation"
        :key="item.path"
        :to="item.path"
        :class="{ selected: isActive(item.path) }"
        ><el-icon><component :is="item.icon" /></el-icon
        ><span>{{ item.short }}</span></router-link
      >
    </nav>
  </Teleport>
</template>
<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const initial = computed(() =>
  (userStore.displayName || 'C').slice(0, 1).toUpperCase(),
)
const dateLabel = new Intl.DateTimeFormat('zh-CN', {
  month: 'long',
  day: 'numeric',
  weekday: 'long',
}).format(new Date())
const navigation = [
  { path: '/home', label: '成长首页', short: '首页', icon: 'House' },
  { path: '/planning', label: '职业规划', short: '规划', icon: 'Guide' },
  {
    path: '/interview',
    label: '模拟面试',
    short: '面试',
    icon: 'ChatLineRound',
  },
  { path: '/knowledge', label: '个人题库', short: '题库', icon: 'Collection' },
  { path: '/profile', label: '历史记录', short: '记录', icon: 'Clock' },
]
const isActive = (path) =>
  route.path === path ||
  (path === '/interview' && route.path.startsWith('/interview/'))
function handleCommand(command) {
  if (command === 'profile') router.push('/personal-profile')
}
</script>
<style scoped>
.app-shell {
  min-height: 100dvh;
}
.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  width: 232px;
  background: #fff;
  border-right: 1px solid var(--line);
  display: flex;
  flex-direction: column;
  padding: 30px 18px 0;
  z-index: 30;
}
.brand {
  display: flex;
  align-items: center;
  gap: 11px;
  text-decoration: none;
  font-size: 19px;
  font-weight: 700;
  letter-spacing: -0.5px;
  padding: 0 10px;
}
.brand-suffix {
  display: block;
  font-size: 10px;
  font-weight: 500;
  color: var(--muted);
  letter-spacing: 0.12em;
  margin-top: 0;
}
.nav-caption {
  font-size: 10px;
  letter-spacing: 0.12em;
  color: #7e889a;
  margin: 44px 18px 14px;
}
.desktop-nav {
  display: grid;
  gap: 6px;
}
.desktop-nav a {
  display: flex;
  align-items: center;
  padding: 13px 18px;
  gap: 13px;
  text-decoration: none;
  color: #656f81;
  font-size: 14px;
  border-radius: 11px;
  transition:
    background 0.2s,
    color 0.2s;
}
.desktop-nav a:hover {
  background: #f1f3f7;
  color: var(--ink);
}
.desktop-nav a.selected {
  background: #edf4ff;
  color: #1d4ed8;
  font-weight: 650;
}
.desktop-nav .el-icon {
  font-size: 20px;
}
.nav-dot {
  width: 5px;
  height: 5px;
  background: #2563eb;
  border-radius: 50%;
  margin-left: auto;
}
.sidebar-bottom {
  margin-top: auto;
  padding-top: 30px;
}
.side-note {
  background: #edf0f6;
  border: 1px solid #dbe0e9;
  border-radius: 14px;
  padding: 16px;
  margin: 0 4px 24px;
}
.note-symbol {
  font-size: 27px;
  color: #5c6c87;
  line-height: 1.2;
  display: block;
  margin-bottom: 8px;
}
.side-note b {
  font-size: 13px;
  font-weight: 600;
}
.side-note p {
  font-size: 11px;
  color: #6c7789;
  margin-top: 8px;
  line-height: 1.9;
}
.side-user {
  border: 0;
  border-top: 1px solid var(--line);
  background: transparent;
  display: flex;
  align-items: center;
  text-align: left;
  width: 100%;
  padding: 20px 6px;
  gap: 10px;
  color: var(--ink);
}
.side-user b {
  font-size: 12px;
  display: block;
  max-width: 125px;
  overflow: hidden;
  text-overflow: ellipsis;
}
.side-user small {
  display: block;
  color: var(--muted);
  font-size: 10px;
  margin-top: 2px;
}
.side-user > .el-icon {
  margin-left: auto;
}
.avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: #dee4ed;
  color: #495262;
  flex-shrink: 0;
  font-size: 13px;
  font-weight: 700;
}
.workspace {
  margin-left: 232px;
  min-width: 0;
}
.topbar {
  height: 84px;
  border-bottom: 1px solid var(--line);
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 42px;
  background: rgba(248, 250, 255, 0.94);
}
.breadcrumb {
  display: flex;
  gap: 14px;
  color: #818b9c;
  font-size: 12px;
}
.breadcrumb b {
  color: var(--ink);
  font-weight: 500;
}
.topbar-right {
  display: flex;
  align-items: center;
  gap: 20px;
}
.today {
  font-size: 11px;
  color: var(--muted);
}
.topbar-divider {
  width: 1px;
  height: 20px;
  background: var(--line);
}
.account-button {
  border: 0;
  display: flex;
  align-items: center;
  gap: 9px;
  background: transparent;
  color: var(--ink);
}
.account-name {
  font-size: 12px;
  max-width: 120px;
  text-overflow: ellipsis;
  overflow: hidden;
  white-space: nowrap;
}
.main-content {
  padding: 34px 42px 20px;
  max-width: 1432px;
  margin: 0 auto;
  min-height: calc(100dvh - 147px);
  outline: none;
}
.workspace-footer {
  max-width: 1432px;
  padding: 20px 42px 26px;
  display: flex;
  justify-content: space-between;
  color: #8a93a3;
  font-size: 10px;
  letter-spacing: 0.025em;
  margin: 0 auto;
}
.mobile-brand,
.mobile-nav {
  display: none;
}
.skip-link {
  position: fixed;
  top: 12px;
  left: 250px;
  transform: translateY(-200%);
  opacity: 0;
  pointer-events: none;
  background: white;
  padding: 10px 18px;
  z-index: 100;
  border: 1px solid var(--brand);
  border-radius: 8px;
}
.skip-link:focus {
  transform: translateY(0);
  opacity: 1;
  pointer-events: auto;
}
@media (max-width: 1100px) and (min-width: 768px) {
  .sidebar {
    width: 202px;
    padding-inline: 12px;
  }
  .workspace {
    margin-left: 202px;
  }
  .brand {
    font-size: 16px;
    gap: 8px;
  }
  .main-content {
    padding-inline: 26px;
  }
  .topbar {
    padding-inline: 26px;
  }
  .today {
    display: none;
  }
}
@media (max-width: 767px) {
  .sidebar,
  .breadcrumb,
  .today,
  .topbar-divider,
  .account-name,
  .account-button > .el-icon,
  .workspace-footer {
    display: none;
  }
  .workspace {
    margin-left: 0;
  }
  .topbar {
    height: 66px;
    padding: 0 20px;
    padding-top: env(safe-area-inset-top, 0px);
    box-sizing: content-box;
    background: #f7f8fb;
  }
  .mobile-brand {
    display: flex;
    align-items: center;
    gap: 9px;
    font-size: 18px;
    letter-spacing: -0.5px;
    text-decoration: none;
    font-weight: 700;
  }
  .mobile-brand :deep(.brand-mark) {
    width: 31px;
    height: 31px;
    border-radius: 10px;
  }
  .mobile-brand :deep(svg) {
    width: 25px;
    height: 25px;
  }
  .main-content {
    padding: 26px 20px calc(98px + env(safe-area-inset-bottom, 0px));
    min-height: calc(100dvh - 66px);
  }
  .mobile-nav {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    padding: 8px 8px calc(8px + env(safe-area-inset-bottom, 0px));
    border-top: 1px solid var(--line);
    background: #fff;
    z-index: 1000;
    isolation: isolate;
    box-shadow: 0 -4px 22px #1e355205;
  }
  .mobile-nav a {
    text-decoration: none;
    color: #7e8899;
    display: flex;
    align-items: center;
    flex-direction: column;
    gap: 3px;
    font-size: 10px;
    padding: 6px 4px;
    border-radius: 10px;
    min-height: 50px;
  }
  .mobile-nav .el-icon {
    font-size: 21px;
  }
  .mobile-nav a.selected {
    color: var(--brand);
    background: #ebeef4;
    font-weight: 650;
  }
  .skip-link {
    left: 16px;
  }
}
@media (max-height: 700px) and (min-width: 768px) {
  .side-note {
    display: none;
  }
}
</style>
