# 纸上留白

一个使用 **Astro 7 + TypeScript** 构建的静态个人网站。整体采用“东方纸墨 × 雾蓝留白”风格，包含公开内容页面和完全运行在浏览器中的私人空间。

当前仓库对应的网站地址为：<https://Zhouzhouzhou620.github.io/>。

## 当前功能

- 博客：Content Collections、日期倒序、年份归档、标签、摘要、上一篇与下一篇。
- 数字花园：独立集合、幼苗／生长中／成熟状态、标签与状态前端筛选、相关笔记。
- 项目与关于：项目、精选状态、技术标签、联系入口和友链均由 TypeScript 数据文件驱动。
- 私人空间：IndexedDB 本地笔记的新建、编辑、删除、搜索、手动保存，以及 JSON 导入／导出。
- 数据异常提示：结合 `localStorage` 访问标记和 IndexedDB 初始化元数据检测数据库清空。
- 全站响应式导航、清晰的键盘焦点、移动端布局和 `prefers-reduced-motion` 支持。
- GitHub Actions 自动构建并部署到 GitHub Pages。

第一版不包含后端、账号系统、在线评论、云端同步、AI 对话、信件或记忆库。

## 环境要求与本地运行

- Node.js **22.23.4 或更高版本**，推荐 Node.js 24。
- npm 9.6.5 或更高版本。
- 主要版本：Astro `^7.5.3`、TypeScript `^7.1.2`，实际安装版本以 `package-lock.json` 为准。

```bash
npm install
npm run dev
```

开发服务器默认地址为 `http://localhost:4321/`。终端如果提示端口被占用，会自动使用其他可用端口，以终端输出为准。

```bash
npm run build
npm run preview
```

- `npm run build`：生成可部署的 `dist/` 静态目录。
- `npm run preview`：在本地预览生产构建。
- `npm ci`：已存在锁文件时，按锁文件安装依赖，适用于 GitHub Actions。

### 常见安装或构建问题

1. **出现 `EBADENGINE` 或 Astro 无法启动**：通常是 Node.js 版本低于 `22.23.4`。使用 `node --version` 检查后升级 Node.js，再删除 `node_modules` 并重新执行 `npm install`。
2. **GitHub Actions 中 `npm ci` 提示缺少锁文件**：先在本地执行 `npm install`，并将生成的 `package-lock.json` 一起提交。
3. **部署后样式或详情链接 404**：通常是项目仓库的 `base` 配置不正确。参见下方“域名与 base”。
4. **端口无法访问**：检查终端中的实际地址，或执行 `npm run dev -- --host 0.0.0.0` 允许局域网访问。
5. **`npm audit` 提示 `css-what` / `domutils` 漏洞**：当前最新稳定版 Astro 7.5.3 的构建期 SVG 优化依赖 `svgo`，其传递依赖会触发这些审计报告。它们不涉及私人空间的网络请求或用户文本渲染。目前没有保持 Astro 7.5.3 不变的审计修复版本；`npm audit fix --force` 会把 Astro 强制降级到 5.15.9，因此不要执行该命令。后续上游发布兼容补丁后，可执行 `npm install astro@latest`、重新构建并再次运行 `npm audit`。若未来允许上传不可信 SVG，应先单独做安全校验。

## 目录说明

```text
src/
  content.config.ts          # Astro 当前版本的内容集合配置
  content/
    blog/                   # 博客 Markdown 与文章内相对图片
    garden/                 # 数字花园 Markdown
  data/
    site.ts                 # 域名、base、站点名称、导航和外部链接
    projects.ts             # 项目数据
    friends.ts              # 友链数据
  layouts/
    BaseLayout.astro        # 全站 HTML 与共享布局
  components/               # 导航、页脚、文章／笔记／项目卡片等
  pages/                    # 静态路由与私人空间入口
  scripts/private/
    db.ts                   # IndexedDB Promise 封装和原子替换事务
    notes.ts                # 笔记创建、更新、排序和搜索
    backup.ts               # 备份校验、导入元数据和 JSON 下载
    ui.ts                   # 安全 DOM 渲染、表单和弹窗
    main.ts                 # 页面状态与业务流程编排
  styles/global.css         # 颜色变量、排版、响应式与私人空间样式
public/
  favicon.svg
  .nojekyll                 # 避免 Pages 的 Jekyll 流程忽略 _astro 资源
.github/workflows/deploy.yml
```

Astro 5 起推荐把集合配置放在 `src/content.config.ts`，因此本项目使用该位置，而不是旧版的 `src/content/config.ts`。两个内容目录只保存 Markdown 和文章实际使用的本地资源，没有额外空文件。

## 新增博客文章

在 `src/content/blog/` 新建 `.md` 文件，例如 `my-first-post.md`：

```yaml
---
title: 我的第一篇文章
date: 2026-12-23
updated: 2026-12-23
tags: [写作, Astro]
category: 随笔
summary: 用一两句话概括本文内容。
draft: false
---

这里开始写正文。
```

- `updated`、`category` 可省略；其他字段应保留。
- `draft: true` 的文章不会进入列表，也不会生成详情页。
- 文件名会成为详情路由，例如 `my-first-post.md` 对应 `/blog/my-first-post/`。
- 正文支持 Astro Markdown 的标题、代码块、引用、列表、图片和表格。
- 文章图片推荐放在同一目录并使用相对路径，例如 `![图片说明](./my-image.png)`。这样构建时会自动处理资源，部署到子路径也不容易失效。
- 不要使用无意义的图片或空 `alt` 来替代正文图片说明；纯装饰图片才使用空 `alt`。

## 新增数字花园笔记

在 `src/content/garden/` 新建 `.md` 文件，例如 `my-note.md`：

```yaml
---
title: 一条长期维护的笔记
created: 2026-12-23
updated: 2026-12-23
tags: [知识管理]
status: seedling
summary: 这条笔记目前关注的问题。
related: [example-note]
---

先记录当前理解，之后继续修订。
```

状态取值与页面显示如下：

| 值 | 中文状态 | 建议含义 |
| --- | --- | --- |
| `seedling` | 幼苗 | 初步想法或少量资料 |
| `growing` | 生长中 | 已有结构，仍在修订 |
| `evergreen` | 成熟 | 内容相对稳定 |

`related` 填写其他笔记的文件标识，不需要 `.md` 后缀。当前版本同时支持标准 Markdown 链接，详情页会渲染有效的相关笔记，不存在的标识会被忽略。

### 后续实现双向链接的方案

不要通过构建后替换整段 HTML 的方式强行支持 `[[双链]]`。建议在后续阶段编写构建期 `remark` 插件：解析专用 `wiki-link` 语法、根据花园文件标识建立映射，再输出普通链接；同时由集合数据建立反向引用图，在 `getStaticPaths` 中把“被哪些笔记引用”传入详情页。这样可以保留 Astro 的 Markdown 渲染、资源处理和安全转义。

## 修改站点配置

### 站点名称、导航和外部链接

编辑 `src/data/site.ts`：

- `siteConfig.name`：站点名称。
- `siteConfig.description`：站点简介。
- `siteConfig.author`：页脚署名。
- `siteConfig.email`：邮箱，目前仍为占位地址。
- `siteConfig.github`：已配置为当前 GitHub 仓库。
- `siteConfig.csdnBlog`：已配置为你提供的 CSDN 博客。
- `siteConfig.navigation`：导航名称和路径。新增导航项前，应同时创建对应页面，避免死链。

### 域名与 base

`astro.config.mjs` 直接读取 `src/data/site.ts` 中的 `siteUrl` 和 `base`，不需要修改两处。

当前仓库名为 `Zhouzhouzhou620.github.io`，属于用户主页仓库，所以配置为：

```ts
export const siteUrl = "https://Zhouzhouzhou620.github.io";
export const base = "/";
```

如果将来部署到 `https://用户名.github.io/仓库名/`，则改为：

```ts
export const siteUrl = "https://用户名.github.io";
export const base = "/仓库名/";
```

`base` 的首尾斜杠都应保留。站内 Astro 组件通过 `withBase()` 生成链接；新增站内页面或资源链接时也应使用该函数。

### 项目和友链

- 项目：编辑 `src/data/projects.ts`。`featured: true` 的项目会进入首页精选区，首页最多显示 3 个。`cover` 可省略，缺省时使用 CSS 占位封面，不请求外部图片。
- 友链：编辑 `src/data/friends.ts`，每项包含名称、地址和简介。现有友链是占位内容，可直接替换或删除。

## 配置 GitHub Pages 与 Actions

1. 将本项目文件（包括 `.github/workflows/deploy.yml` 和 `package-lock.json`）推送到 `Zhouzhouzhou620/Zhouzhouzhou620.github.io` 的 `main` 分支。
2. 打开仓库 **Settings → Pages**。
3. 在 **Build and deployment** 中，将 **Source** 设为 **GitHub Actions**。
4. 推送到 `main`，或在 **Actions** 页面手动运行“部署到 GitHub Pages”。
5. 工作流会先执行 `npm ci`、`npm run build`，再上传 `dist/` 并发布。
6. 部署完成后访问 <https://Zhouzhouzhou620.github.io/>。

工作流只请求 Pages 部署所需的权限，不使用私人密钥或第三方部署令牌。如果默认分支不是 `main`，需要同步修改 `.github/workflows/deploy.yml` 中的分支名。

## 私人空间：存储与使用

访问 `/private/`。所有功能都在浏览器中执行，没有网络 API。

### 数据结构

- 数据库：`personal-space-db`
- IndexedDB 版本：`1`
- `notes` object store：以 `id` 为主键保存笔记。
- `meta` object store：保存 `initialized`、`schemaVersion`、`warningAcknowledged` 和 `updatedAt`。
- `localStorage` 键：`personal-space-visited`，只记录访问标记，不保存笔记或密码。

笔记使用显式保存：编辑后点击“保存修改”，状态区会显示“保存中”“已保存”或具体失败原因。切换文章、删除和导入前会提示未保存修改。笔记按更新时间倒序排列，搜索范围包含标题、正文和标签。

本版正文按纯文本处理，**没有 Markdown 预览功能**，因此未安装 `marked` 或 `DOMPurify`。列表中的用户内容只通过 `textContent` 写入 DOM，不通过 `innerHTML` 解析。公开博客的 Markdown 由 Astro 在构建时渲染。

如果以后增加私人笔记 Markdown 预览，可安装成熟依赖：

```bash
npm install marked dompurify
```

先用 `marked` 解析，再用 `DOMPurify.sanitize()` 消毒结果；不能直接把用户输入或未经消毒的 Markdown 结果赋给 `innerHTML`。

### 导出备份

点击“导出备份”，浏览器会下载类似 `personal-space-backup-2026-12-23.json` 的文件。未保存的编辑内容不在备份中，导出前会提示。

```json
{
  "app": "personal-space",
  "schemaVersion": 1,
  "exportedAt": "2026-12-23T08:00:00.000Z",
  "data": {
    "notes": [],
    "meta": {
      "key": "app",
      "initialized": true,
      "schemaVersion": 1,
      "warningAcknowledged": false,
      "updatedAt": 1782297600000
    }
  }
}
```

### 导入备份

1. 点击“导入备份”并选择 `.json` 文件。
2. 应用会检查 JSON 语法、`app`、`schemaVersion`、`data` 结构，以及每条笔记的必要字段和时间戳。
3. 确认框会明确提示：备份中的全部笔记将**覆盖当前全部笔记和初始化元数据**。
4. 清空与写入在同一个 IndexedDB 事务中完成；校验或事务失败不会留下半份导入数据。
5. 成功后重新读取笔记和元数据，并刷新页面列表。

错误扩展名、损坏 JSON、缺字段和错误版本都会显示具体原因，不应导致页面崩溃。当前采用全量覆盖策略，不支持按 ID 合并或冲突处理。

### 数据库清空提示

- 第一次成功初始化时写入 `initialized: true`，并记录 `personal-space-visited`。
- 后续访问如果存在访问标记，却缺少有效初始化元数据，会显示“检测到异常：数据库清空”弹窗。
- “导入备份文件”会打开同一个备份导入流程；成功导入会重新写入初始化元数据。
- “无视，关闭此提示”会写入 `initialized: true` 和 `warningAcknowledged: true`。
- 如果之后数据库再次被清空而访问标记仍在，仍会重新提示。

**已知限制**：如果浏览器同时清除 `localStorage` 和 IndexedDB，访问标记也会消失，这个检测机制无法触发。无痕模式、存储策略或浏览器禁用本地存储也会影响检测。因此，定期导出 JSON 备份仍然必要。

### 安全边界

- 数据不会上传到 GitHub、CSDN 或其他服务器。
- 清除浏览器数据、更换浏览器或设备、使用无痕模式，都可能导致数据无法访问。
- 第一版没有账号密码、服务端加密或密钥恢复机制，不适合保存高度敏感信息。
- 不应把密码明文保存在 IndexedDB 或 `localStorage`。未来增加加密时，需要单独设计密钥派生、认证加密算法、恢复密钥、版本迁移和备份兼容方案。

## 后续阶段建议

- 公开内容：全文搜索、独立标签页、RSS、分页、评论、目录与阅读时间。
- 数字花园：构建期双链与反向链接、关系图、笔记修订历史。
- 内容与性能：图片压缩、结构化数据、站点地图、社交分享图。
- 私人空间：按 ID 合并、冲突处理、增量导入、自动保存、Markdown 安全预览。
- 安全与同步：经过专门设计的密码加密、可选云端同步、跨设备迁移。
- 扩展模块：AI 助手、信件和记忆库；建议继续在 `src/scripts/private/` 下按独立模块扩展，并明确各自的本地数据模型。

## 本次验证与后续自检

已在本机完成以下验证：

- `npm install` 成功；`npx tsc --noEmit` 通过。
- `npm run dev` 可正常启动；`npm run build` 成功生成 10 个静态页面。
- 真实浏览器检查了全部导航、博客 Markdown 元素、花园筛选与相关笔记、项目和关于页。
- 私人空间的新建、编辑、搜索、删除、刷新后持久化、有效备份覆盖导入均通过。
- 损坏 JSON、缺少必要字段和错误扩展名均显示具体错误，原数据保持不变。
- 导出流程成功生成浏览器下载动作；备份输出与导入使用同一份 TypeScript 数据结构。
- 数据库清空提示的访问标记、初始化、忽略后写入和再次触发逻辑已按代码路径检查。

后续修改内容后可再次执行：

```bash
npx tsc --noEmit
npm run build
```

建议继续在浏览器中复查移动端菜单、导出文件回导和数据库清空弹窗。测试异常提示前请先导出重要笔记，避免测试数据丢失。
