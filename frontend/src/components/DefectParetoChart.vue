<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { BarChart, LineChart } from "echarts/charts";
import {
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
} from "echarts/components";
import { init, use } from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { defectTypeLabels, formatNumber, formatPercent, labelFor } from "../displayMappings";

use([
  BarChart,
  LineChart,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
  CanvasRenderer,
]);

const props = defineProps({
  items: { type: Array, required: true },
  totalQuantity: { type: Number, required: true },
});

const chartElement = ref(null);
let chartInstance = null;
let resizeObserver = null;

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function tooltipFormatter(parameters) {
  const parameter = Array.isArray(parameters) ? parameters[0] : parameters;
  const item = props.items[parameter?.dataIndex];
  if (!item) return "";
  return [
    `缺陷名称：<strong>${escapeHtml(labelFor(defectTypeLabels, item.defect_type))}</strong>`,
    `缺陷数量：${escapeHtml(formatNumber(item.quantity))}`,
    `占比：${escapeHtml(formatPercent(item.percentage))}`,
    `累计占比：${escapeHtml(formatPercent(item.cumulative_percentage))}`,
  ].join("<br/>");
}

function chartOption() {
  const labels = props.items.map((item) => labelFor(defectTypeLabels, item.defect_type));
  const totalQuantity = Math.max(0, Math.round(Number(props.totalQuantity) || 0));
  let cumulativeQuantity = 0;
  const cumulativePercentages = props.items.map((item) => {
    cumulativeQuantity += Number(item.quantity) || 0;
    return totalQuantity > 0 ? (cumulativeQuantity / totalQuantity) * 100 : 0;
  });
  return {
    animationDuration: 450,
    animationDurationUpdate: 280,
    backgroundColor: "transparent",
    color: ["#54d6af", "#75b7cf"],
    grid: {
      left: 80,
      right: 84,
      top: 64,
      bottom: 82,
      containLabel: false,
    },
    legend: {
      top: 0,
      left: "center",
      itemWidth: 18,
      itemHeight: 10,
      textStyle: { color: "#b8cbc6" },
      data: ["缺陷数量", "累计占比"],
    },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow", shadowStyle: { color: "rgba(84, 214, 175, 0.06)" } },
      backgroundColor: "#10241f",
      borderColor: "#3c6659",
      borderWidth: 1,
      padding: [10, 12],
      textStyle: { color: "#e9f5f2", lineHeight: 22 },
      formatter: tooltipFormatter,
    },
    xAxis: {
      type: "category",
      boundaryGap: true,
      data: labels,
      axisTick: { alignWithLabel: true, lineStyle: { color: "#36544c" } },
      axisLine: { lineStyle: { color: "#547069" } },
      axisLabel: {
        color: "#b8cbc6",
        interval: 0,
        rotate: props.items.length > 4 ? 24 : 0,
        margin: 14,
        width: 82,
        overflow: "break",
      },
    },
    yAxis: [
      {
        type: "value",
        min: 0,
        max: totalQuantity,
        minInterval: 1,
        splitNumber: 5,
        name: "缺陷数量",
        nameGap: 18,
        nameTextStyle: { color: "#9db2ac" },
        axisLabel: { color: "#9db2ac", formatter: (value) => `${Math.round(value)}` },
        axisLine: { show: true, lineStyle: { color: "#547069" } },
        splitLine: { lineStyle: { color: "rgba(126, 158, 149, 0.14)" } },
      },
      {
        type: "value",
        min: 0,
        max: 100,
        interval: 20,
        name: "累计占比",
        nameGap: 18,
        nameTextStyle: { color: "#9db2ac" },
        axisLabel: { color: "#9db2ac", formatter: "{value}%" },
        axisLine: { show: true, lineStyle: { color: "#547069" } },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: "缺陷数量",
        type: "bar",
        xAxisIndex: 0,
        yAxisIndex: 0,
        barMinWidth: 28,
        barMaxWidth: 82,
        barCategoryGap: "32%",
        data: props.items.map((item, index) => ({
          value: item.quantity,
          itemStyle: {
            color: index === 0 ? "#d6ae54" : "#54bfa0",
            borderRadius: [4, 4, 0, 0],
          },
        })),
      },
      {
        name: "累计占比",
        type: "line",
        xAxisIndex: 0,
        yAxisIndex: 1,
        data: cumulativePercentages,
        symbol: "circle",
        symbolSize: 8,
        smooth: false,
        lineStyle: { color: "#75b7cf", width: 3 },
        itemStyle: { color: "#a8d6e4", borderColor: "#183f4d", borderWidth: 2 },
        markLine: {
          silent: true,
          symbol: "none",
          label: {
            show: true,
            formatter: "80%参考线",
            color: "#a9b9b5",
            position: "insideEndTop",
          },
          lineStyle: { color: "#778d87", type: "dashed", width: 1.2 },
          data: [{ yAxis: 80 }],
        },
      },
    ],
  };
}

async function renderChart() {
  await nextTick();
  if (!chartElement.value || props.items.length === 0) return;
  if (!chartInstance) chartInstance = init(chartElement.value, null, { renderer: "canvas" });
  chartInstance.setOption(chartOption(), { notMerge: true });
}

watch(() => props.items, renderChart, { deep: true });

onMounted(() => {
  renderChart();
  if (typeof ResizeObserver !== "undefined") {
    resizeObserver = new ResizeObserver(() => chartInstance?.resize());
    resizeObserver.observe(chartElement.value);
  }
});

onBeforeUnmount(() => {
  resizeObserver?.disconnect();
  chartInstance?.dispose();
  chartInstance = null;
});
</script>

<template>
  <section class="pareto-chart-block">
    <div class="pareto-title-row">
      <div>
        <h4>缺陷帕累托分析</h4>
        <p>柱形表示缺陷数量，折线表示累计占比。</p>
      </div>
    </div>
    <div
      v-show="items.length > 0"
      ref="chartElement"
      class="pareto-chart"
      role="img"
      aria-label="缺陷数量柱状图与累计占比折线图"
    ></div>
    <div v-if="items.length === 0" class="pareto-empty-state" role="status">
      当前批次暂无缺陷记录
    </div>
  </section>
</template>

<style scoped>
.pareto-chart-block {
  margin-top: 20px;
  border: 1px solid #214139;
  border-radius: 14px;
  padding: 18px;
  background: #091a16;
}

.pareto-title-row h4 {
  margin: 0;
  color: #dff7f0;
  font-size: 18px;
}

.pareto-title-row p {
  margin: 7px 0 0;
  color: #829b94;
  font-size: 12px;
}

.pareto-chart {
  width: 100%;
  height: 410px;
  margin-top: 8px;
}

.pareto-empty-state {
  margin-top: 16px;
  border: 1px dashed #3b6257;
  border-radius: 12px;
  padding: 48px 20px;
  color: #a9bcb7;
  text-align: center;
  background: #0d211c;
}

@media (max-width: 650px) {
  .pareto-chart-block {
    padding: 14px 8px;
  }

  .pareto-title-row {
    padding: 0 8px;
  }

  .pareto-chart {
    height: 390px;
  }
}
</style>
