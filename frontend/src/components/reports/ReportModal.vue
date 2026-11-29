<template>
  <div v-if="open && report" class="report-backdrop" @click.self="$emit('close')">
    <section
      class="report-modal"
      role="dialog"
      aria-modal="true"
      aria-labelledby="report-title"
    >
      <header>
        <div>
          <p class="kicker">AI PATROL REPORT</p>
          <h2 id="report-title">智能巡检日报</h2>
        </div>
        <button type="button" aria-label="关闭日报" @click="$emit('close')">×</button>
      </header>

      <div class="report-meta">
        <span>{{ report.provider === 'deepseek' ? 'DeepSeek 生成' : '规则模板生成' }}</span>
        <span :class="`risk-${report.sections.risk_level}`">
          风险等级：{{ riskLabel }}
        </span>
      </div>

      <div class="fact-grid">
        <div>
          <span>任务耗时</span>
          <strong>{{ report.facts.duration_seconds }} 秒</strong>
        </div>
        <div>
          <span>巡检覆盖</span>
          <strong>
            {{ report.facts.visited_waypoints.length }} /
            {{ report.facts.total_waypoints }}
          </strong>
        </div>
        <div>
          <span>异常数量</span>
          <strong>{{ report.facts.anomaly_count }}</strong>
        </div>
        <div>
          <span>路线修订</span>
          <strong>v{{ report.facts.route_revisions }}</strong>
        </div>
      </div>

      <article>
        <h3>执行摘要</h3>
        <p>{{ report.sections.summary }}</p>
      </article>
      <article>
        <h3>覆盖情况</h3>
        <p>{{ report.sections.coverage }}</p>
      </article>
      <article>
        <h3>异常情况</h3>
        <p>{{ report.sections.anomaly_summary }}</p>
      </article>
      <article>
        <h3>建议动作</h3>
        <ul>
          <li v-for="item in report.sections.recommendations" :key="item">
            {{ item }}
          </li>
        </ul>
      </article>
    </section>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  report: { type: Object, default: null },
})

defineEmits(['close'])

const riskLabel = computed(
  () =>
    ({
      low: '低',
      medium: '中',
      high: '高',
    })[props.report?.sections?.risk_level] || '未知',
)
</script>

<style scoped>
.report-backdrop {
  position: fixed;
  z-index: 100;
  inset: 0;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgba(12, 31, 42, 0.55);
  backdrop-filter: blur(4px);
}

.report-modal {
  width: min(680px, 100%);
  max-height: min(84vh, 820px);
  overflow: auto;
  padding: 26px;
  border-radius: 20px;
  background: #fff;
  box-shadow: 0 28px 80px rgba(10, 28, 40, 0.28);
}

header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
}

.kicker {
  margin: 0 0 4px;
  color: #0f766e;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.16em;
}

h2 {
  margin: 0;
  color: #162733;
}

header button {
  width: 34px;
  height: 34px;
  border: 0;
  border-radius: 50%;
  color: #526675;
  background: #f0f4f6;
  cursor: pointer;
  font-size: 22px;
}

.report-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 18px 0;
}

.report-meta span {
  padding: 5px 9px;
  border-radius: 999px;
  color: #526675;
  background: #eef3f6;
  font-size: 11px;
  font-weight: 700;
}

.report-meta .risk-low {
  color: #0f766e;
  background: #ccfbf1;
}

.report-meta .risk-medium {
  color: #a16207;
  background: #fef3c7;
}

.report-meta .risk-high {
  color: #b42318;
  background: #fee4e2;
}

.fact-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}

.fact-grid div {
  padding: 12px;
  border: 1px solid #e5eaf0;
  border-radius: 12px;
  background: #f9fbfc;
}

.fact-grid span {
  display: block;
  color: #8193a0;
  font-size: 10px;
}

.fact-grid strong {
  display: block;
  margin-top: 5px;
  color: #203541;
  font-size: 16px;
}

article {
  margin-top: 18px;
}

article h3 {
  margin: 0 0 6px;
  color: #203541;
  font-size: 14px;
}

article p,
article li {
  color: #5c7080;
  font-size: 13px;
  line-height: 1.7;
}

article p {
  margin: 0;
}

article ul {
  margin: 0;
  padding-left: 18px;
}

@media (max-width: 600px) {
  .fact-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
