# Schema.org 全量类型百科与使用指南 (Schema.org Explorer)

一个纯前端、零构建依赖的交互式单页百科应用，覆盖 Schema.org 全部 **1,485** 个类型、数据类型与枚举值，提供中英文说明、继承层级树、属性清单与实时 JSON-LD / Microdata 代码生成。

## 主要特性

- **100% 全量覆盖**：收录 825 个实体类型、96 个枚举类型、546 个枚举取值与 18 个基础数据类型（包含 Core、Pending、Health、Bib、Auto 等词表）。
- **多维检索与筛选**：支持中英文类型名、说明与属性全局搜索（快捷键 `/`），支持按类型分类、一级大类与词表范围筛选。
- **双视图切换**：提供「详情与用法」与「全量索引表」两种浏览模式，支持层级树展开/折叠/快速定位。
- **代码生成与主题切换**：实时生成 JSON-LD / Microdata 示例，支持浅色 / 深色主题切换及移动端响应式抽屉导航。

## 快速开始

本项目为纯静态站点，无需安装依赖或构建：

1. 直接用浏览器打开 `index.html`，或启动任意本地静态服务器：

```bash
python3 -m http.server 8000
```

2. 在浏览器中访问 `http://localhost:8000`。

## 项目结构

```text
.
├── index.html            # 页面入口
├── styles.css            # 样式与浅色/深色主题
├── app.js                # 交互逻辑、类型图谱索引与代码生成
├── data/
│   └── schema-data.js    # 预生成的 Schema.org 全量结构化数据
└── scripts/
    └── build-data.py     # 从 Schema.org 官方数据源生成 schema-data.js 的构建脚本
```
