<script setup>
import { onMounted, ref } from "vue";

const apiUrl = import.meta.env.VITE_API_URL || "http://localhost:8000";
const health = ref("checking");
const query = ref("Analyze lot LOT-000901");
const report = ref(null);
const error = ref("");
const loading = ref(false);
const listSections = [
  { key: "Facts", title: "Facts" },
  { key: "Evidence", title: "Evidence" },
  { key: "Possible Root Cause", title: "Possible Root Cause" },
  { key: "Recommended Action", title: "Recommended Action" },
];
const scalarSections = [
  { key: "Predicted Root Cause", title: "Predicted Root Cause" },
  { key: "Action Category", title: "Action Category" },
];

function normalizeReport(payload) {
  return {
    Facts: Array.isArray(payload.Facts)
      ? payload.Facts.filter((item) => typeof item === "string")
      : [],
    Evidence: Array.isArray(payload.Evidence)
      ? payload.Evidence.filter((item) => typeof item === "string")
      : [],
    "Possible Root Cause": Array.isArray(payload["Possible Root Cause"])
      ? payload["Possible Root Cause"].filter((item) => typeof item === "string")
      : [],
    "Recommended Action": Array.isArray(payload["Recommended Action"])
      ? payload["Recommended Action"].filter((item) => typeof item === "string")
      : [],
    "Predicted Root Cause":
      typeof payload["Predicted Root Cause"] === "string"
        ? payload["Predicted Root Cause"]
        : "",
    "Action Category":
      typeof payload["Action Category"] === "string" ? payload["Action Category"] : "",
  };
}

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
    report.value = normalizeReport(body);
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : "Analysis failed";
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
          {{ loading ? "Analyzing..." : "Analyze lot" }}
        </button>
      </div>
      <p v-if="error" class="error">{{ error }}</p>
    </section>

    <section v-if="report" class="report-grid">
      <article v-for="section in listSections" :key="section.key">
        <h2>{{ section.title }}</h2>
        <ul>
          <li
            v-for="(item, index) in report[section.key]"
            :key="`${section.key}-${index}`"
          >
            {{ item }}
          </li>
        </ul>
        <p v-if="report[section.key].length === 0" class="empty-value">Not available</p>
      </article>

      <article v-for="section in scalarSections" :key="section.key">
        <h2>{{ section.title }}</h2>
        <p class="scalar-value">{{ report[section.key] || "Not available" }}</p>
      </article>
    </section>
  </main>
</template>
