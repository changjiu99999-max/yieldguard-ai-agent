<script setup>
import { onMounted, ref } from "vue";

const apiUrl = import.meta.env.VITE_API_URL || "http://localhost:8000";
const health = ref("checking");
const query = ref("Analyze lot LOT-000901");
const report = ref(null);
const error = ref("");
const loading = ref(false);

onMounted(async () => {
  try {
    const response = await fetch(`${apiUrl}/health`);
    const body = await response.json();
    health.value = body.status;
  } catch {
    health.value = "offline";
  }
});

async function analyze() {
  loading.value = true;
  error.value = "";
  report.value = null;
  try {
    const response = await fetch(`${apiUrl}/api/v1/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: query.value }),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail || "Analysis failed");
    report.value = body;
  } catch (reason) {
    error.value = reason.message;
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <main>
    <header>
      <div>
        <p class="eyebrow">Manufacturing Intelligence</p>
        <h1>YieldGuard</h1>
      </div>
      <span class="status" :class="health">API {{ health }}</span>
    </header>

    <section class="query-panel">
      <label for="query">Quality analysis request</label>
      <div class="query-row">
        <input id="query" v-model="query" @keyup.enter="analyze" />
        <button :disabled="loading" @click="analyze">
          {{ loading ? "Analyzing…" : "Analyze lot" }}
        </button>
      </div>
      <p v-if="error" class="error">{{ error }}</p>
    </section>

    <section v-if="report" class="report-grid">
      <article v-for="(items, title) in report" :key="title">
        <h2>{{ title }}</h2>
        <ul>
          <li v-for="item in items" :key="item">{{ item }}</li>
        </ul>
      </article>
    </section>
  </main>
</template>
