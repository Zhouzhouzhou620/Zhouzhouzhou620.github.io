export const gardenStatusLabels = {
  seedling: "幼苗",
  growing: "生长中",
  evergreen: "成熟",
} as const;

export type GardenStatus = keyof typeof gardenStatusLabels;

// 日期按 UTC 格式化，避免只有日期的 Markdown  frontmatter 因时区而偏移一天。
export function formatDate(date: Date): string {
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    timeZone: "UTC",
  }).format(date);
}

export function toISODate(date: Date): string {
  return date.toISOString().slice(0, 10);
}
