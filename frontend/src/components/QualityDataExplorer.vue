<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import {
  FALLBACK_TEXT,
  formatDateTime,
  formatMetricValue,
  formatNumber,
  formatPercent,
  formatSpecification,
  inspectionTypeLabels,
  labelFor,
  labelWithCode,
  localizeApiError,
  materialCodeLabels,
  materialRoleLabels,
  productLabels,
  resultLabels,
  stationLabels,
  supplierLabels,
  metricLabels,
} from "../displayMappings";

const props = defineProps({
  apiUrl: { type: String, required: true },
});

const lotId = ref("LOT-000001");
const qualityContext = ref(null);
const datasetSummary = ref(null);
const loadingLot = ref(false);
const lotError = ref("");
const summaryError = ref("");
const selectedSampleLotId = ref("");
const lotSummarySection = ref(null);
const materialSection = ref(null);
const inspectionSection = ref(null);
let activeLotRequestController = null;
let lotRequestSequence = 0;

const summaryFields = [
  { key: "lot_count", label: "生产批次数" },
  { key: "material_lot_count", label: "物料批次数" },
  { key: "material_usage_count", label: "物料使用记录数" },
  { key: "inspection_result_count", label: "检验结果数" },
  { key: "failed_inspection_count", label: "不合格检验数" },
];
const lotSummaryFields = [
  { key: "lot_id", label: "生产批次" },
  { key: "product", label: "产品", format: "product" },
  { key: "yield", label: "批次良率", format: "percent" },
  { key: "started_at", label: "开始生产时间", format: "date" },
  { key: "completed_at", label: "完成生产时间", format: "date" },
  { key: "legacy_material_batch", label: "原物料批次" },
];
const uatSamples = [
  {
    lotId: "LOT-000001",
    label: "完整数据样例",
    description: "包含三类物料用途和四条合格检验记录。",
    target: "lot-summary",
  },
  {
    lotId: "LOT-000902",
    label: "物料含水率偏高样例",
    description: "锡膏追溯记录中可观察到较高的含水率测量值。",
    target: "materials",
  },
  {
    lotId: "LOT-000871",
    label: "检验不合格样例",
    description: "一项自动光学检验测量值低于规格下限。",
    target: "inspections",
  },
  {
    lotId: "LOT-000851",
    label: "检验历史不足样例",
    description: "该生产批次仅有一条检验记录。",
    target: "inspections",
  },
];
const acceptanceChecks = [
  "批次基本信息正常显示",
  "三类物料用途正常显示",
  "供应商信息正常显示",
  "物料含水率正常显示",
  "检验规格正常显示",
  "合格/不合格状态容易区分",
  "数据概览正常显示",
  "检验历史不足案例可以识别",
];

function stringOrFallback(value) {
  return typeof value === "string" && value.trim() ? value : FALLBACK_TEXT;
}

function numberOrNull(value) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function normalizeQualityContext(payload) {
  const lot = payload && typeof payload.lot === "object" ? payload.lot : {};
  const materials = Array.isArray(payload?.materials) ? payload.materials : [];
  const inspections = Array.isArray(payload?.inspections) ? payload.inspections : [];
  return {
    lot: {
      lot_id: stringOrFallback(lot.lot_id),
      product: stringOrFallback(lot.product),
      yield: numberOrNull(lot.yield),
      started_at: stringOrFallback(lot.started_at),
      completed_at: stringOrFallback(lot.completed_at),
      legacy_material_batch: stringOrFallback(lot.legacy_material_batch),
    },
    materials: materials.map((item) => ({
      usage_role: stringOrFallback(item?.usage_role),
      material_lot_id: stringOrFallback(item?.material_lot_id),
      material_code: stringOrFallback(item?.material_code),
      supplier_code: stringOrFallback(item?.supplier_code),
      received_at: stringOrFallback(item?.received_at),
      incoming_quality_score: numberOrNull(item?.incoming_quality_score),
      moisture_pct: numberOrNull(item?.moisture_pct),
    })),
    inspections: inspections.map((item) => ({
      station: stringOrFallback(item?.station),
      machine: stringOrFallback(item?.machine),
      inspection_type: stringOrFallback(item?.inspection_type),
      metric_name: stringOrFallback(item?.metric_name),
      numeric_value: numberOrNull(item?.numeric_value),
      lower_spec: numberOrNull(item?.lower_spec),
      upper_spec: numberOrNull(item?.upper_spec),
      result: item?.result === "pass" || item?.result === "fail" ? item.result : null,
      inspected_at: stringOrFallback(item?.inspected_at),
    })),
  };
}

function normalizeDatasetSummary(payload) {
  return {
    lot_count: numberOrNull(payload?.lot_count),
    material_lot_count: numberOrNull(payload?.material_lot_count),
    material_usage_count: numberOrNull(payload?.material_usage_count),
    inspection_result_count: numberOrNull(payload?.inspection_result_count),
    failed_inspection_count: numberOrNull(payload?.failed_inspection_count),
  };
}

function formatLotValue(field, value) {
  if (field.format === "percent") return formatPercent(value);
  if (field.format === "date") return formatDateTime(value);
  if (field.format === "product") return labelWithCode(productLabels, value);
  return value;
}

async function loadSummary() {
  summaryError.value = "";
  try {
    const response = await fetch(`${props.apiUrl}/api/v1/data/summary`);
    const body = await response.json();
    if (!response.ok) {
      summaryError.value = "暂时无法获取数据概览，请稍后重试。";
      return;
    }
    datasetSummary.value = normalizeDatasetSummary(body);
  } catch {
    datasetSummary.value = null;
    summaryError.value = "无法连接数据服务，请确认服务已启动后重试。";
  }
}

function scrollToTarget(target) {
  const targetSections = {
    "lot-summary": lotSummarySection,
    materials: materialSection,
    inspections: inspectionSection,
  };
  targetSections[target]?.value?.scrollIntoView({
    behavior: "smooth",
    block: "start",
  });
}

async function loadSample(sample) {
  selectedSampleLotId.value = sample.lotId;
  await loadLot(sample.lotId, sample.target);
}

function clearSampleSelection() {
  selectedSampleLotId.value = "";
}

async function loadLot(selectedLotId = lotId.value, scrollTarget = "lot-summary") {
  const normalizedLotId = String(selectedLotId).trim().toUpperCase();
  lotId.value = normalizedLotId;
  if (!normalizedLotId) {
    activeLotRequestController?.abort();
    activeLotRequestController = null;
    lotRequestSequence += 1;
    loadingLot.value = false;
    lotError.value = "请输入生产批次编号，例如 LOT-000901。";
    return;
  }

  activeLotRequestController?.abort();
  const requestController = new AbortController();
  activeLotRequestController = requestController;
  const requestSequence = ++lotRequestSequence;
  loadingLot.value = true;
  lotError.value = "";
  try {
    const response = await fetch(
      `${props.apiUrl}/api/v1/lots/${encodeURIComponent(normalizedLotId)}/quality-context`,
      { signal: requestController.signal },
    );
    const body = await response.json();
    if (requestSequence !== lotRequestSequence) return;
    if (!response.ok) {
      lotError.value = localizeApiError(body?.detail, {
        lotId: normalizedLotId,
        status: response.status,
      });
      return;
    }
    qualityContext.value = normalizeQualityContext(body);
    await nextTick();
    if (requestSequence === lotRequestSequence) scrollToTarget(scrollTarget);
  } catch (reason) {
    if (reason instanceof DOMException && reason.name === "AbortError") return;
    if (requestSequence !== lotRequestSequence) return;
    lotError.value = "无法连接质量数据服务，请确认服务已启动后重试。";
  } finally {
    if (requestSequence === lotRequestSequence) {
      loadingLot.value = false;
      activeLotRequestController = null;
    }
  }
}

onMounted(loadSummary);
onBeforeUnmount(() => activeLotRequestController?.abort());
</script>

<template>
  <section class="feature-heading">
    <p class="section-kicker">第一阶段 / 工作包A 可视化验收</p>
    <h2>质量数据追溯</h2>
    <p>查看生产批次、物料和检验等可观测记录，不展示任何隐藏评估标签。</p>
  </section>

  <section class="overview-section">
    <div class="section-title-row">
      <div>
        <p class="section-kicker">数据库实时统计</p>
        <h3>数据概览</h3>
      </div>
      <button type="button" class="secondary-button" @click="loadSummary">刷新统计</button>
    </div>
    <p v-if="summaryError" class="error">{{ summaryError }}</p>
    <div class="summary-grid">
      <article v-for="field in summaryFields" :key="field.key" class="summary-card">
        <span>{{ field.label }}</span>
        <strong>{{ formatNumber(datasetSummary?.[field.key] ?? null) }}</strong>
      </article>
    </div>
  </section>

  <section class="uat-samples">
    <p class="section-kicker">快速验收路径</p>
    <h3>验收样例批次</h3>
    <div class="sample-grid">
      <button
        v-for="sample in uatSamples"
        :key="sample.lotId"
        type="button"
        class="sample-card"
        :class="{ selected: selectedSampleLotId === sample.lotId }"
        :aria-pressed="selectedSampleLotId === sample.lotId"
        @click="loadSample(sample)"
      >
        <strong>{{ sample.label }}</strong>
        <span>{{ sample.lotId }}</span>
        <small>{{ sample.description }}</small>
      </button>
    </div>
  </section>

  <section class="query-panel explorer-query">
    <label for="lot-id">生产批次</label>
    <div class="query-row">
      <input
        id="lot-id"
        v-model="lotId"
        placeholder="LOT-000901"
        @input="clearSampleSelection"
        @keyup.enter="loadLot()"
      />
      <button type="button" :disabled="loadingLot" @click="loadLot()">
        {{ loadingLot ? "正在加载…" : "加载并查看" }}
      </button>
    </div>
    <p v-if="loadingLot" class="loading-note" aria-live="polite">
      正在加载生产批次 {{ lotId }}，当前页面内容将保持显示。
    </p>
    <p v-if="lotError" class="error">{{ lotError }}</p>
  </section>

  <template v-if="qualityContext">
    <section ref="lotSummarySection" class="data-section">
      <p class="section-kicker">生产批次信息</p>
      <h3>批次基本信息</h3>
      <dl class="lot-summary-grid">
        <div v-for="field in lotSummaryFields" :key="field.key">
          <dt>{{ field.label }}</dt>
          <dd>{{ formatLotValue(field, qualityContext.lot[field.key]) }}</dd>
        </div>
      </dl>
    </section>

    <section ref="materialSection" class="data-section">
      <p class="section-kicker">物料关联与来源</p>
      <h3>物料追溯</h3>
      <div class="material-grid">
        <article
          v-for="material in qualityContext.materials"
          :key="`${material.usage_role}-${material.material_lot_id}`"
          class="material-card"
          :class="{
            'observable-highlight':
              selectedSampleLotId === 'LOT-000902' && material.usage_role === 'solder_paste',
          }"
        >
          <div class="material-role-row">
            <span>物料用途</span>
            <strong class="role-badge">
              {{ labelFor(materialRoleLabels, material.usage_role) }}
            </strong>
          </div>
          <dl>
            <div><dt>物料批次</dt><dd>{{ material.material_lot_id }}</dd></div>
            <div>
              <dt>物料编码</dt>
              <dd>{{ labelWithCode(materialCodeLabels, material.material_code) }}</dd>
            </div>
            <div>
              <dt>供应商</dt>
              <dd>{{ labelWithCode(supplierLabels, material.supplier_code) }}</dd>
            </div>
            <div>
              <dt>来料质量评分</dt>
              <dd>{{ formatNumber(material.incoming_quality_score) }}</dd>
            </div>
            <div>
              <dt>含水率</dt>
              <dd>{{ formatPercent(material.moisture_pct) }}</dd>
            </div>
            <div><dt>收货时间</dt><dd>{{ formatDateTime(material.received_at) }}</dd></div>
          </dl>
        </article>
      </div>
      <p v-if="qualityContext.materials.length === 0" class="empty-value">
        暂无物料使用记录。
      </p>
    </section>

    <section ref="inspectionSection" class="data-section">
      <p class="section-kicker">质量检验测量事实</p>
      <div class="inspection-title-row">
        <h3>检验结果</h3>
        <span class="record-count">检验记录：{{ qualityContext.inspections.length }} 条</span>
      </div>
      <p
        v-if="qualityContext.inspections.length > 0 && qualityContext.inspections.length <= 1"
        class="sparse-data-note"
      >
        当前批次检验记录较少
      </p>
      <div class="table-scroll">
        <table>
          <thead>
            <tr>
              <th>工站</th>
              <th>设备</th>
              <th>检验类型</th>
              <th>检验项目</th>
              <th>测量值</th>
              <th>规格要求</th>
              <th>判定</th>
              <th>检验时间</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(inspection, index) in qualityContext.inspections"
              :key="`${inspection.station}-${inspection.metric_name}-${index}`"
            >
              <td>{{ labelWithCode(stationLabels, inspection.station) }}</td>
              <td>{{ inspection.machine }}</td>
              <td>{{ labelFor(inspectionTypeLabels, inspection.inspection_type) }}</td>
              <td>{{ labelFor(metricLabels, inspection.metric_name) }}</td>
              <td>{{ formatMetricValue(inspection.numeric_value, inspection.metric_name) }}</td>
              <td>
                {{
                  formatSpecification(
                    inspection.lower_spec,
                    inspection.upper_spec,
                    inspection.metric_name,
                  )
                }}
              </td>
              <td>
                <span class="result-badge" :class="inspection.result || 'unknown'">
                  {{ labelFor(resultLabels, inspection.result) }}
                </span>
              </td>
              <td>{{ formatDateTime(inspection.inspected_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="qualityContext.inspections.length === 0" class="empty-value">
        暂无检验记录。
      </p>
    </section>
  </template>

  <section class="acceptance-panel">
    <p class="section-kicker">人工验收</p>
    <h3>第一阶段 / 工作包A 产品验收</h3>
    <p>请在页面实际确认后再手动勾选，系统不会自动判定通过。</p>
    <label v-for="item in acceptanceChecks" :key="item" class="check-row">
      <input type="checkbox" />
      <span>{{ item }}</span>
    </label>
  </section>
</template>
