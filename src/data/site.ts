// 部署到 https://用户名.github.io/ 时，siteUrl 使用自己的域名，base 保持 "/"。
// 部署到项目仓库时，siteUrl 仍为 https://用户名.github.io，base 改为 "/仓库名/"。
export const siteUrl = "https://Zhouzhouzhou620.github.io";
export const base = "/";

export const siteConfig = {
  name: "纸上留白",
  description: "记录文章、养护笔记，也收藏一些认真完成的小作品。",
  author: "Zhouzhouzhou620",
  // 邮箱仍为占位信息，上线前可替换为自己的地址。
  email: "your-name@example.com",
  github: "https://github.com/Zhouzhouzhou620/Zhouzhouzhou620.github.io",
  csdnBlog: "https://blog.csdn.net/2502_90990236?type=blog",
  navigation: [
    { label: "首页", href: "/" },
    { label: "博客", href: "/blog/" },
    { label: "数字花园", href: "/garden/" },
    { label: "项目", href: "/projects/" },
    { label: "关于", href: "/about/" },
    { label: "私人空间", href: "/private/" },
  ],
} as const;
