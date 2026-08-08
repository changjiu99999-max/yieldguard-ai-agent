export const FALLBACK_TEXT = "暂无数据";

export const rootCauseLabels = Object.freeze({
  machine_drift: "设备漂移",
  material_issue: "物料异常",
  process_parameter_shift: "工艺参数漂移",
  no_abnormality: "未发现明显异常",
  undetermined: "暂无法确定",
});

export const actionCategoryLabels = Object.freeze({
  equipment_calibration_and_containment: "设备校准与批次隔离",
  material_quarantine_and_inspection: "物料隔离与来料复检",
  process_recipe_control: "工艺参数与配方管控",
  standard_monitoring: "常规监控",
  engineering_investigation: "工程分析调查",
});

export const materialRoleLabels = Object.freeze({
  solder_paste: "锡膏",
  bare_board: "裸板",
  component_set: "电子元器件",
});

export const stationLabels = Object.freeze({
  SMT: "SMT贴片",
  REFLOW: "回流焊",
  AOI: "AOI自动光学检测",
  TEST: "功能测试",
});

export const inspectionTypeLabels = Object.freeze({
  solder_paste_inspection: "锡膏印刷检验",
  thermal_profile: "回流焊温度曲线检验",
  optical_inspection: "自动光学检验",
  functional_test: "功能检验",
});

export const metricLabels = Object.freeze({
  placement_accuracy_mm: "贴装精度",
  material_moisture_pct: "物料含水率",
  feeder_alarm_count: "供料器报警次数",
  peak_temperature_c: "回流焊峰值温度",
  conveyor_speed_m_min: "输送速度",
  calibration_offset_mm: "设备校准偏移量",
  false_call_rate_pct: "AOI误判率",
  pass_rate_pct: "一次通过率",
  solder_joint_acceptance_pct: "焊点接受率",
  paste_deposit_height_um: "锡膏印刷厚度",
  functional_pass_rate_pct: "功能测试通过率",
});

export const productLabels = Object.freeze({
  "PCB-CTRL-A": "控制板A型",
  "PCB-POWER-B": "电源板B型",
  "PCB-SENSOR-C": "传感器板C型",
});

export const supplierLabels = Object.freeze({
  "SUP-01": "苏州华新材料有限公司",
  "SUP-02": "昆山联创电子有限公司",
  "SUP-03": "无锡精工电子有限公司",
  "SUP-04": "常州恒芯科技有限公司",
  "SUP-05": "上海瑞科电子有限公司",
});

export const materialCodeLabels = Object.freeze({
  "SOLDER-PASTE-X": "无铅锡膏",
  "BARE-BOARD-A": "六层PCB裸板",
  "COMPONENT-KIT-B": "SMT元器件套件",
});

export const resultLabels = Object.freeze({
  pass: "合格",
  fail: "不合格",
});

export const defectTypeLabels = Object.freeze({
  inspection_false_reject: "AOI误判",
  component_shift: "元件偏移",
  solder_bridge: "焊锡桥连",
  missing_component: "元件缺失",
  insufficient_solder: "少锡",
  open_circuit: "开路",
  functional_failure: "功能测试失败",
  cosmetic_scratch: "外观划伤",
  minor_cosmetic: "轻微外观缺陷",
  component_tombstone: "元器件立碑",
});

export const machineLabels = Object.freeze({
  UNASSIGNED: "未关联设备",
});

const metricFormats = Object.freeze({
  placement_accuracy_mm: { unit: "mm", specification: "maximum" },
  material_moisture_pct: { unit: "%", specification: "maximum" },
  feeder_alarm_count: { unit: "次", specification: "maximum" },
  peak_temperature_c: { unit: "℃", specification: "range" },
  conveyor_speed_m_min: { unit: "m/min", specification: "range" },
  calibration_offset_mm: { unit: "mm", specification: "range" },
  false_call_rate_pct: { unit: "%", specification: "maximum" },
  pass_rate_pct: { unit: "%", specification: "minimum" },
  solder_joint_acceptance_pct: { unit: "%", specification: "minimum" },
  paste_deposit_height_um: { unit: "μm", specification: "range" },
  functional_pass_rate_pct: { unit: "%", specification: "minimum" },
});

export function labelFor(mapping, value) {
  if (typeof value !== "string" || !value.trim()) return FALLBACK_TEXT;
  return mapping[value] || value;
}

export function labelWithCode(mapping, value) {
  const label = labelFor(mapping, value);
  if (label === FALLBACK_TEXT || label === value) return label;
  return `${label}（${value}）`;
}

export function formatNumber(value) {
  return typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 4 }).format(value)
    : FALLBACK_TEXT;
}

export function formatPercent(value) {
  return typeof value === "number" && Number.isFinite(value)
    ? `${formatNumber(value)}%`
    : FALLBACK_TEXT;
}

export function formatDateTime(value) {
  if (typeof value !== "string" || !value.trim()) return FALLBACK_TEXT;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return FALLBACK_TEXT;
  const parts = new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(date);
  const part = (type) => parts.find((item) => item.type === type)?.value || "";
  return `${part("year")}-${part("month")}-${part("day")} ${part("hour")}:${part("minute")}`;
}

export function formatMetricValue(value, metricName) {
  const formatted = formatNumber(value);
  if (formatted === FALLBACK_TEXT) return formatted;
  const unit = metricFormats[metricName]?.unit;
  return unit ? `${formatted} ${unit}` : formatted;
}

export function formatSpecification(lower, upper, metricName) {
  const hasLower = typeof lower === "number" && Number.isFinite(lower);
  const hasUpper = typeof upper === "number" && Number.isFinite(upper);
  if (!hasLower && !hasUpper) return FALLBACK_TEXT;

  const format = metricFormats[metricName] || {};
  const suffix = format.unit ? ` ${format.unit}` : "";
  if (format.specification === "maximum" && hasUpper) {
    return `≤ ${formatNumber(upper)}${suffix}`;
  }
  if (format.specification === "minimum" && hasLower) {
    return `≥ ${formatNumber(lower)}${suffix}`;
  }
  if (hasLower && hasUpper) {
    return `${formatNumber(lower)}～${formatNumber(upper)}${suffix}`;
  }
  if (hasUpper) return `≤ ${formatNumber(upper)}${suffix}`;
  return `≥ ${formatNumber(lower)}${suffix}`;
}

export function localizeApiError(detail, { lotId = "", status = 0 } = {}) {
  if (status === 404 || /Lot\s+LOT-\d{6}\s+was not found/i.test(String(detail))) {
    return `未找到生产批次 ${lotId || "该编号"}，请检查批次编号是否正确。`;
  }
  if (/lot identifier/i.test(String(detail))) {
    return "请输入有效的生产批次编号，例如 LOT-000901。";
  }
  return "请求处理失败，请稍后重试。";
}
