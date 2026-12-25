# 智能体 AI 漫游指南 · 在线阅读网站

> _The Hitchhiker's Guide to Agentic AI: From Foundations to Systems_ 中文翻译版在线阅读网站。

🌐 **在线阅读网址（GitHub Pages）**：[https://weiyuansuisuipingan.github.io/agentic-ai-guide-web/](https://weiyuansuisuipingan.github.io/agentic-ai-guide-web/)

[![Online Docs](https://img.shields.io/badge/在线阅读-GitHub%20Pages-10b981?style=for-the-badge)](https://weiyuansuisuipingan.github.io/agentic-ai-guide-web/)
[![License: CC BY-SA 4.0](https://img.shields.io/badge/License-CC%20BY--SA%204.0-blue?style=for-the-badge)](https://creativecommons.org/licenses/by-sa/4.0/)

本项目基于 [Chasing1020/agentic-ai-guide-zh](https://github.com/Chasing1020/agentic-ai-guide-zh)（原作：Haggai Roitman《The Hitchhiker's Guide to Agentic AI: From Foundations to Systems》v1.3），将全书 6 大部分、30 章正文、5 篇卷首导读、72 张原书配图、108 道测验题与完整参考文献构建为静态在线阅读站点。

## 网站特性

- **三栏文档阅读架构**：左侧可折叠 `LEARNING MAP` 章节目录、中间沉浸式正文阅读区、右侧吸顶 `本页目录` 滚动高亮
- **全书路线图首页**：仿现代工程教程门户设计，提供 6 大板块卡片与 30 章目录速达
- **明暗双主题切换**：支持 Light / Dark 模式持久化切换，代码块高亮随主题自动切换
- **完整数学公式与代码渲染**：基于 KaTeX 渲染全部行内/行间公式，Highlight.js 高亮 Python/Bash/JSON 代码并支持一键复制
- **多样化提示框与图示**：还原原书 `核心要点`、`直觉理解`、`思考题`、`实例解析`、`注意与陷阱` 五类提示框，支持图片点击放大（Lightbox）
- **第 28 章交互式自测模式**：支持一键隐藏 108 道测验题解答，逐题独立点击展开核对
- **站内全文检索**：支持 `Ctrl + K` 快捷搜索全书章节、标题与正文关键词
- **完整文献与交叉引用**：1400+ 引用徽章直接跳转至参考文献库对应条目

## 目录结构

```text
agentic-ai-guide-zh-web/
├── source/          # 原书 LaTeX 源码、BibTeX 与 figures 配图
├── src/assets/      # 站点样式 (style.css / docs.css)、脚本 (docs.js) 与 Logo
├── scripts/
│   └── build.py     # 纯 Python 静态站点生成器（LaTeX + BibTeX -> 静态 HTML）
├── docs/            # 生成的静态网站产物（可直接部署至 GitHub Pages）
├── LICENSE          # CC BY-SA 4.0 许可证
└── README.md
```

## 本地预览与重新构建

需要 Python 3.10+（无需额外第三方 Python 依赖）：

```bash
# 重新从 source/ 构建静态网站到 docs/
python scripts/build.py

# 启动本地静态预览服务器
python -m http.server 8765 --directory docs
```

然后访问 `http://localhost:8765/`。

## 版权与署名（CC BY-SA 4.0）

- **原作者**：Haggai Roitman — *The Hitchhiker's Guide to Agentic AI: From Foundations to Systems*
- **中文译者**：Jiancong Zhu ([@Chasing1020](https://github.com/Chasing1020)) — [agentic-ai-guide-zh](https://github.com/Chasing1020/agentic-ai-guide-zh)
- **许可证**：本衍生在线阅读版本同样依据 [Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/) 开源发布。
