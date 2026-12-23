// 为站内路径补上 Astro 的 base，避免项目仓库部署后出现死链。
export function withBase(path: string): string {
  const base = import.meta.env.BASE_URL;
  return `${base}${path.replace(/^\//, "")}`;
}
