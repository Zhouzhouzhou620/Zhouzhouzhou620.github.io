export interface Project {
  name: string;
  description: string;
  technologies: string[];
  github: string;
  demo: string;
  cover?: string;
  featured: boolean;
}

// 首项使用当前网站的真实仓库，其余为演示内容；cover 留空即可使用 CSS 占位封面。
export const projects: Project[] = [
  {
    name: "纸上留白",
    description: "一个包含博客、数字花园和浏览器本地笔记的个人网站骨架。",
    technologies: ["Astro", "TypeScript", "CSS"],
    github: "https://github.com/Zhouzhouzhou620/Zhouzhouzhou620.github.io",
    demo: "https://Zhouzhouzhou620.github.io/",
    featured: true,
  },
  {
    name: "内容整理工具",
    description: "项目简介占位：用于整理链接、摘录和主题资料的小型工具。",
    technologies: ["JavaScript", "Markdown"],
    github: "https://github.com/your-username/project-two",
    demo: "https://your-username.github.io/project-two/",
    featured: true,
  },
  {
    name: "阅读清单",
    description: "项目简介占位：记录阅读主题、进度与简短心得。",
    technologies: ["HTML", "CSS"],
    github: "https://github.com/your-username/project-three",
    demo: "https://your-username.github.io/project-three/",
    featured: false,
  },
];
