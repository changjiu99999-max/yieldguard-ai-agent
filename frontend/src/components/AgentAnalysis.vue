<script setup>
import { ref } from "vue";
import {
  FALLBACK_TEXT,
  actionCategoryLabels,
  labelFor,
  localizeApiError,
  rootCauseLabels,
} from "../displayMappings";

const props = defineProps({
  apiUrl: { type: String, required: true },
});

const query = ref("分析生产批次 LOT-000901");
const report = ref(null);
const error = ref("");
const loading = ref(false);
const listSections = [
  { key: "Facts", title: "事实信息" },
  { key: "Evidence", title: "分析证据" },
  { key: "Possible Root Cause", title: "可能根因" },
  { key: "Recommended Action", title: "改善建议" },
];
const scalarSections = [
  { key: "Predicted Root Cause", title: "根因候选" },
  { key: "Action Category", title: "建议措施类别" },
];

function formatScalar(key, value) {
  if (key === "Predicted Root Cause") return labelFor(rootCauseLabels, value);
  if (key === "Action Category") return labelFor(actionCategoryLabels, value);
  return FALLBACK_TEXT;
}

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

async function analyze() {
  loading.value = true;
  error.value = "";
  report.value = null;
  try {
    const response = await fetch(`${props.apiUrl}/api/v1/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: query.value }),
    });
    const body = await response.json();
    if (!response.ok) {
      error.value = localizeApiError(body?.detail, { status: response.status });
      return;
    }
    report.value = normalizeReport(body);
  } catch {
    error.value = "无法连接分析服务，请确认服务已启动后重试。";
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <section class="feature-heading">
    <p class="section-kicker">制造质量智能研判</p>
    <h2>智能分析</h2>
  </section>

  <section class="query-panel">
    <label for="query">质量分析请求</label>
    <div class="query-row">
      <input
        id="query"
        v-model="query"
        placeholder="请输入：分析生产批次 LOT-000901"
        @keyup.enter="analyze"
      />
      <button type="button" :disabled="loading" @click="analyze">
        {{ loading ? "正在分析…" : "开始分析" }}
      </button>
    </div>
    <p v-if="error" class="error">{{ error }}</p>
  </section>

  <section v-if="report" class="report-grid">
    <article v-for="section in listSections" :key="section.key">
      <h3>{{ section.title }}</h3>
      <ul>
        <li
          v-for="(item, index) in report[section.key]"
          :key="`${section.key}-${index}`"
        >
          {{ item }}
        </li>
      </ul>
      <p v-if="report[section.key].length === 0" class="empty-value">{{ FALLBACK_TEXT }}</p>
    </article>

    <article v-for="section in scalarSections" :key="section.key">
      <h3>{{ section.title }}</h3>
      <p class="scalar-value">{{ formatScalar(section.key, report[section.key]) }}</p>
    </article>
  </section>
</template>
