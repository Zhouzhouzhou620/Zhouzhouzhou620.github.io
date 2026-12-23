export interface FriendLink {
  name: string;
  url: string;
  description: string;
}

// 友链名称、地址和简介均为占位内容，替换或删除示例即可。
export const friends: FriendLink[] = [
  {
    name: "友链占位一",
    url: "https://example.com/",
    description: "用一句话介绍这个网站或这里的朋友。",
  },
  {
    name: "友链占位二",
    url: "https://example.com/",
    description: "可以在这里写下共同关注的主题。",
  },
];
