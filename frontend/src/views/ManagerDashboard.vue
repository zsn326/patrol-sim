<template>
  <main class="dashboard-shell">
    <nav class="role-nav" aria-label="角色视角">
      <RouterLink to="/">调度员视角</RouterLink>
      <span class="active">厂长视角</span>
    </nav>

    <section class="empty-state">
      <p class="eyebrow">FACTORY OVERVIEW</p>
      <h1>厂长全局大屏</h1>
      <p>
        Phase 0 已完成角色路由与状态基座。KPI、实时轨迹、异常时间线和 AI
        巡检日报将在后续阶段接入。
      </p>
      <RouterLink class="back-link" to="/">返回调度员工作台</RouterLink>
    </section>
  </main>
</template>

<style>
.dashboard-shell {
  width: min(1080px, calc(100% - 40px));
  margin: 0 auto;
  padding: 48px 0 56px;
}

.role-nav {
  display: inline-flex;
  gap: 4px;
  margin-bottom: 28px;
  padding: 4px;
  border: 1px solid rgba(36, 55, 70, 0.12);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.78);
  font-size: 13px;
}

.role-nav span,
.role-nav a {
  padding: 7px 12px;
  border-radius: 999px;
  color: #607484;
  text-decoration: none;
}

.role-nav span.active {
  color: #0f766e;
  background: #ccfbf1;
  font-weight: 700;
}

.empty-state {
  padding: clamp(28px, 6vw, 64px);
  border: 1px solid rgba(36, 55, 70, 0.12);
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.94);
  box-shadow: 0 18px 45px rgba(27, 48, 61, 0.08);
}

.eyebrow {
  margin: 0 0 8px;
  color: #0f766e;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.2em;
}

.empty-state h1 {
  margin: 0;
  color: #162733;
  font-size: clamp(32px, 5vw, 52px);
  letter-spacing: -0.045em;
}

.empty-state p:not(.eyebrow) {
  max-width: 680px;
  margin: 18px 0 28px;
  color: #5c7080;
  line-height: 1.8;
}

.back-link {
  display: inline-flex;
  padding: 11px 16px;
  border-radius: 10px;
  color: #fff;
  background: #0f766e;
  text-decoration: none;
}

@media (max-width: 800px) {
  .dashboard-shell {
    width: min(620px, calc(100% - 28px));
    padding-top: 30px;
  }
}
</style>
