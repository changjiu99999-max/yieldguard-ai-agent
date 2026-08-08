<script setup>
import { onMounted, ref } from "vue";
import AgentAnalysis from "./components/AgentAnalysis.vue";
import QualityDataExplorer from "./components/QualityDataExplorer.vue";

const apiUrl = import.meta.env.VITE_API_URL || "http://localhost:8000";
const health = ref("checking");
const activeArea = ref("analysis");

onMounted(async () => {
  try {
    const response = await fetch(`${apiUrl}/health`);
    const body = await response.json();
    health.value = body.status;
  } catch {
    health.value = "offline";
  }
});
</script>

<template>
  <main>
    <header>
      <div>
        <p class="eyebrow">电子制造质量智能平台</p>
        <h1>YieldGuard</h1>
      </div>
      <span class="status" :class="health">
        {{ health === "ok" ? "服务正常" : health === "offline" ? "服务离线" : "正在检查服务" }}
      </span>
    </header>

    <nav class="area-tabs" aria-label="YieldGuard功能导航">
      <button
        type="button"
        class="tab-button"
        :class="{ active: activeArea === 'analysis' }"
        :aria-selected="activeArea === 'analysis'"
        @click="activeArea = 'analysis'"
      >
        智能分析
      </button>
      <button
        type="button"
        class="tab-button"
        :class="{ active: activeArea === 'explorer' }"
        :aria-selected="activeArea === 'explorer'"
        @click="activeArea = 'explorer'"
      >
        质量数据追溯
      </button>
    </nav>

    <AgentAnalysis v-if="activeArea === 'analysis'" :api-url="apiUrl" />
    <QualityDataExplorer v-else :api-url="apiUrl" />
  </main>
</template>
