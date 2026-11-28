<template>
  <div class="home">
    <div class="welcome">
      <span class="eyebrow">YOUR NEXT CHAPTER</span>
      <h1>你好，{{ userStore.username }}<span class="greeting-dot">.</span></h1>
      <p>每一次认真准备，都在让机会更近一点。</p>
    </div>
    <section class="home-hero">
      <div class="hero-copy">
        <span class="hero-kicker"><span></span> 为下一步，找到自己的节奏</span>
        <h2>让努力有方向，<br />让面试有底气。</h2>
        <p>
          从真实岗位出发，找到值得补齐的能力。<br
            class="desktop-break"
          />再用一场模拟面试，把准备变成从容表达。
        </p>
        <router-link to="/planning" class="hero-cta"
          >开启我的成长路径 <el-icon><TopRight /></el-icon
        ></router-link>
      </div>
      <div class="growth-art" aria-hidden="true">
        <div class="orbit orbit-one"></div>
        <div class="orbit orbit-two"></div>
        <div class="art-sun"></div>
        <div class="art-label">SMALL STEPS.<br />REAL GROWTH.</div>
        <div class="growth-block block-one"><span>01</span><b>看见方向</b></div>
        <div class="growth-block block-two"><span>02</span><b>找到差距</b></div>
        <div class="growth-block block-three">
          <span>03</span><b>练出底气</b><el-icon><TopRight /></el-icon>
        </div>
      </div>
    </section>
    <div class="section-heading">
      <div>
        <h2>今天，想从哪里开始？</h2>
        <p>两条路径，连接你的目标与下一步行动。</p>
      </div>
      <span class="micro-label section-note">CHOOSE YOUR PATH</span>
    </div>
    <div class="path-grid">
      <router-link to="/planning" class="path-tile planning-tile"
        ><div class="tile-top">
          <span class="tile-icon"
            ><el-icon><Guide /></el-icon></span
          ><span class="path-number">PATH / 01</span>
        </div>
        <h3>先看清方向，再开始准备</h3>
        <p>分析简历与真实岗位的能力差距，<br />生成适合你的学习路线。</p>
        <div class="tile-bottom">
          <span class="tile-tags"
            >简历分析 <i>·</i> 岗位匹配 <i>·</i> 学习规划</span
          ><span class="tile-arrow"
            ><el-icon><ArrowRight /></el-icon
          ></span></div
      ></router-link>
      <router-link to="/interview" class="path-tile interview-tile"
        ><div class="tile-top">
          <span class="tile-icon"
            ><el-icon><ChatLineRound /></el-icon></span
          ><span class="path-number">PATH / 02</span>
        </div>
        <h3>把每一次回答，练得更好</h3>
        <p>在逐题问答与针对性追问中练习，<br />看见亮点，也找到回答的缺口。</p>
        <div class="tile-bottom">
          <span class="tile-tags"
            >模拟面试 <i>·</i> 评分反馈 <i>·</i> 报告复盘</span
          ><span class="tile-arrow"
            ><el-icon><ArrowRight /></el-icon
          ></span></div
      ></router-link>
    </div>
    <div class="home-tools">
      <router-link to="/knowledge"
        ><span class="tool-icon"
          ><el-icon><Collection /></el-icon
        ></span>
        <div>
          <h3>把好问题，留给下次复习</h3>
          <p>在个人题库中回顾收藏与参考答案</p>
        </div>
        <el-icon><ArrowRight /></el-icon></router-link
      ><router-link to="/profile"
        ><span class="tool-icon history"
          ><el-icon><Clock /></el-icon
        ></span>
        <div>
          <h3>接着上一次，继续进步</h3>
          <p>查看规划、继续面试或回顾报告</p>
        </div>
        <el-icon><ArrowRight /></el-icon
      ></router-link>
    </div>
  </div>
</template>
<script setup>
import { useUserStore } from '../stores/user'
const userStore = useUserStore()
</script>
<style scoped>
.welcome {
  margin: 0 0 26px;
}
.welcome h1 {
  font-size: 28px;
  font-weight: 650;
  letter-spacing: -0.04em;
}
.welcome p {
  margin-top: 7px;
  color: var(--muted);
  font-size: 13px;
}
.greeting-dot {
  color: #82a56f;
}
.home-hero {
  background: #1c483d;
  border-radius: 22px;
  color: #f8faf2;
  min-height: 322px;
  position: relative;
  overflow: hidden;
  display: grid;
  grid-template-columns: 1.15fr 1fr;
}
.hero-copy {
  padding: 35px 38px;
  position: relative;
  z-index: 2;
}
.hero-kicker {
  display: flex;
  gap: 8px;
  align-items: center;
  color: #c3d8bf;
  font-size: 11px;
}
.hero-kicker > span {
  width: 5px;
  height: 5px;
  background: #b9d28d;
  border-radius: 50%;
}
.hero-copy h2 {
  font-size: clamp(28px, 3.3vw, 42px);
  font-weight: 550;
  letter-spacing: -0.045em;
  line-height: 1.45;
  margin: 16px 0 13px;
}
.hero-copy p {
  font-size: 12px;
  line-height: 1.9;
  color: #b8cec0;
}
.hero-cta {
  display: inline-flex;
  align-items: center;
  gap: 26px;
  background: #d5e5af;
  color: #244b35;
  padding: 11px 17px;
  border-radius: 9px;
  font-size: 12px;
  font-weight: 650;
  text-decoration: none;
  margin-top: 23px;
  min-height: 42px;
}
.hero-cta:hover {
  background: #e3edc9;
}
.growth-art {
  position: relative;
  min-width: 0;
  isolation: isolate;
}
.orbit {
  position: absolute;
  width: 290px;
  height: 290px;
  border: 1px solid #739f7950;
  border-radius: 50%;
  right: -30px;
  top: 15px;
}
.orbit-two {
  width: 380px;
  height: 380px;
  top: -30px;
  right: -75px;
}
.art-sun {
  height: 54px;
  width: 54px;
  border-radius: 50%;
  background: #c9d99b;
  position: absolute;
  top: 50px;
  right: 64px;
}
.art-label {
  position: absolute;
  top: 50px;
  left: 14px;
  color: #94b09a;
  font-size: 9px;
  line-height: 1.7;
  letter-spacing: 0.12em;
}
.growth-block {
  position: absolute;
  width: 31%;
  bottom: 0;
  padding: 19px 18px;
  border: 1px solid #76976d60;
  border-bottom: none;
  background: #315c47;
  border-radius: 13px 13px 0 0;
}
.growth-block span {
  font-size: 11px;
  opacity: 0.6;
  display: block;
}
.growth-block b {
  font-size: 12px;
  font-weight: 500;
  display: block;
  margin-top: 7px;
}
.block-one {
  left: 0;
  height: 103px;
  background: #315b47;
}
.block-two {
  left: 31%;
  height: 164px;
  background: #587853;
}
.block-three {
  left: 62%;
  height: 225px;
  background: #9ab576;
  color: #264831;
}
.block-three > .el-icon {
  position: absolute;
  bottom: 24px;
  right: 20px;
  font-size: 34px;
}
.path-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}
.path-tile {
  border: 1px solid var(--line);
  border-radius: 18px;
  background: #fff;
  padding: 25px 28px 21px;
  text-decoration: none;
  transition:
    transform 0.2s,
    border-color 0.2s,
    box-shadow 0.2s;
  min-width: 0;
}
.path-tile:hover {
  transform: translateY(-3px);
  border-color: #b7cbb9;
  box-shadow: 0 8px 24px #203b3608;
}
.tile-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}
.tile-icon {
  width: 44px;
  height: 44px;
  display: grid;
  place-items: center;
  background: #edf3e8;
  color: #477049;
  border-radius: 13px;
  font-size: 23px;
}
.interview-tile .tile-icon {
  background: #f7eee1;
  color: #9d7445;
}
.path-number {
  font-size: 10px;
  color: #9ca69c;
  letter-spacing: 0.1em;
}
.path-tile h3 {
  font-size: 18px;
  font-weight: 650;
  letter-spacing: -0.025em;
}
.path-tile p {
  color: var(--muted);
  font-size: 12px;
  line-height: 1.9;
  margin: 10px 0 21px;
}
.tile-bottom {
  border-top: 1px solid #edf0e9;
  padding-top: 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.tile-tags {
  color: #6d7f6e;
  font-size: 10px;
}
.tile-tags i {
  margin: 0 8px;
  font-style: normal;
  color: #abb7a4;
}
.tile-arrow {
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border: 1px solid #e2e8dd;
  border-radius: 50%;
  color: #53734f;
}
.home-tools {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin: 20px 0 10px;
}
.home-tools > a {
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 20px 22px;
  border: 1px solid var(--line);
  border-radius: 15px;
  background: #fafbf7;
  text-decoration: none;
}
.home-tools h3 {
  font-size: 13px;
  font-weight: 550;
}
.home-tools p {
  font-size: 11px;
  color: var(--muted);
  margin-top: 4px;
}
.home-tools > a > .el-icon {
  margin-left: auto;
  flex-shrink: 0;
  color: #8b9b87;
}
.tool-icon {
  display: grid;
  place-items: center;
  width: 37px;
  height: 37px;
  flex-shrink: 0;
  border-radius: 10px;
  color: #658064;
  background: #edf1e6;
  font-size: 20px;
}
@media (max-width: 1050px) {
  .hero-copy {
    padding: 30px;
  }
  .growth-block {
    padding-inline: 12px;
  }
  .art-label {
    left: 0;
  }
  .art-sun {
    right: 30px;
  }
  .path-tile {
    padding: 23px;
  }
  .tile-tags i {
    margin-inline: 4px;
  }
  .home-tools > a {
    padding: 18px;
    gap: 10px;
  }
}
@media (max-width: 767px) {
  .welcome h1 {
    font-size: 25px;
  }
  .welcome {
    margin-bottom: 23px;
  }
  .home-hero {
    grid-template-columns: 1fr;
    min-height: 0;
    border-radius: 18px;
  }
  .hero-copy {
    padding: 27px 25px 30px;
  }
  .hero-copy h2 {
    font-size: 33px;
  }
  .hero-copy p {
    font-size: 12px;
    max-width: 270px;
  }
  .growth-art {
    display: none;
  }
  .hero-copy::after {
    content: '';
    position: absolute;
    width: 180px;
    height: 180px;
    border: 1px solid #9dbb8050;
    border-radius: 50%;
    right: -100px;
    top: 36px;
    z-index: -1;
  }
  .hero-cta {
    margin-top: 22px;
  }
  .section-heading {
    margin-top: 29px;
  }
  .section-heading h2 {
    font-size: 18px;
  }
  .section-heading p {
    font-size: 11px;
  }
  .section-note {
    display: none;
  }
  .path-grid {
    grid-template-columns: 1fr;
    gap: 13px;
  }
  .path-tile {
    padding: 21px 23px 17px;
  }
  .tile-top {
    margin-bottom: 15px;
  }
  .path-tile p {
    margin-bottom: 17px;
  }
  .tile-tags {
    font-size: 11px;
  }
  .home-tools {
    grid-template-columns: 1fr;
    gap: 12px;
    margin-top: 16px;
  }
  .home-tools > a {
    padding: 18px 20px;
  }
  .home-tools h3 {
    font-size: 13px;
  }
  .home-tools p {
    font-size: 11px;
  }
}
</style>
