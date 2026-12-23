import { defineConfig } from "astro/config";
import { base, siteUrl } from "./src/data/site";

export default defineConfig({
  // 域名和子路径统一在 src/data/site.ts 中修改。
  site: siteUrl,
  base,
  markdown: {
    shikiConfig: {
      theme: "github-light",
    },
  },
});
