<template>
  <section class="agent-card">
    <div class="agent-heading">
      <div>
        <p class="kicker">AI AGENT</p>
        <h3>自然语言调度</h3>
      </div>
      <span v-if="sourceLabel" class="source-badge" :class="source">
        {{ sourceLabel }}
      </span>
    </div>

    <textarea
      v-model="prompt"
      rows="3"
      maxlength="500"
      placeholder="例如：去检查右上角，有异常就报警"
      :disabled="loading"
      @keydown.ctrl.enter.prevent="submit"
      @keydown.meta.enter.prevent="submit"
    />

    <button type="button" class="agent-submit" :disabled="loading" @click="submit">
      {{ loading ? '正在解析并寻路…' : '解析并寻路' }}
    </button>

    <p v-if="error" class="agent-message error">{{ error }}</p>
    <p v-else-if="explanation" class="agent-message">{{ explanation }}</p>
  </section>
</template>

<script setup>
import { ref } from 'vue'

defineProps({
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  explanation: { type: String, default: '' },
  source: { type: String, default: '' },
  sourceLabel: { type: String, default: '' },
})

const emit = defineEmits(['submit'])
const prompt = ref('去检查右上角，有异常就报警')

const submit = () => {
  const value = prompt.value.trim()
  if (value) emit('submit', value)
}
</script>

<style scoped>
.agent-card {
  margin: 18px 0;
  padding: 15px;
  border: 1px solid rgba(15, 118, 110, 0.22);
  border-radius: 14px;
  background:
    radial-gradient(circle at 100% 0, rgba(45, 212, 191, 0.15), transparent 55%),
    #f8fdfc;
}

.agent-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.kicker {
  margin: 0 0 2px;
  color: #0f766e;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.14em;
}

h3 {
  margin: 0;
  color: #162733;
  font-size: 16px;
}

.source-badge {
  padding: 3px 7px;
  border-radius: 999px;
  color: #0f766e;
  background: #ccfbf1;
  font-size: 10px;
  font-weight: 700;
  white-space: nowrap;
}

.source-badge.rule {
  color: #a16207;
  background: #fef3c7;
}

textarea {
  width: 100%;
  margin-top: 12px;
  padding: 10px 11px;
  resize: vertical;
  border: 1px solid #cfd9e1;
  border-radius: 9px;
  color: #203541;
  background: #fff;
  font: inherit;
  font-size: 12px;
  line-height: 1.6;
}

textarea:focus {
  border-color: #0f9f90;
  outline: 2px solid rgba(20, 184, 166, 0.16);
}

.agent-submit {
  width: 100%;
  margin-top: 8px;
  padding: 9px 12px;
  border: 0;
  border-radius: 9px;
  color: #fff;
  background: #0f766e;
  cursor: pointer;
  font-size: 12px;
  font-weight: 750;
}

.agent-submit:disabled {
  cursor: wait;
  opacity: 0.6;
}

.agent-message {
  margin: 9px 0 0;
  color: #607484;
  font-size: 11px;
  line-height: 1.55;
}

.agent-message.error {
  color: #b42318;
}
</style>
