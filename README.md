# Design Studio · 通用设计工作室

一次安装，支持 Word 排版、网页、微信小程序、App、PPT、海报、信息图和动效。助手根据交付物选择工作流。Word 和 Product UI 模块均已内置，无需安装其他 Skill、运行连接脚本或修改配置。

> 用 design-studio 美化这份 Word，面向竞赛评委，保留原文和数字，自动择优，交付可编辑 DOCX 和 PDF。

[![展览策划、田野调查和观测年报](docs/word/gallery.jpg)](docs/word/gallery.jpg)

## 安装

在支持 Skill 的助手中发送下面这句话即可。

> 请从 https://github.com/yybscjh123/design-studio 安装仓库根目录的 design-studio Skill，保留全部子目录。

也可以在 Windows PowerShell 中为 Codex 安装，完成后新开会话。

~~~powershell
git clone https://github.com/yybscjh123/design-studio.git "$HOME/.codex/skills/design-studio"
~~~

已通过 Git 安装的用户可在该目录执行 git pull --ff-only。旧版独立 Word 技能不再需要。用 ZIP 安装时将解压后的根文件夹改名为 design-studio，放入技能目录。

完整 Word 流程需要能读图、执行命令和委派子代理的助手，以及 Python 3.10+、Windows 和支持 COM 的桌面版 Word 或 WPS。首次使用缺少 Python 包时，助手按[依赖清单](modules/word/requirements.txt)在工作区建虚拟环境安装，需要网络及安装权限。其他设计任务按需使用各自的工具。

## 产品界面设计

> 用 design-studio 为社区菜场设计微信小程序和网页版。顾客今晚选菜、明早自提。先给我看三种方向，选好再做可点击原型。

同一份需求先探索六个构思，再选三种不同的布局和操作路径。各端并排看稿，只选一次。选定后保留品牌和素材，分别检查网页键盘操作、小程序胶囊与安全区、App 系统导航与返回。已定稿或局部修改直接沿用现有方向。

| A · 逛鲜菜摊 | B · 照单买菜 | C · 明早一篮 |
| --- | --- | --- |
| ![A](docs/product/A-wechat.png) | ![B](docs/product/B-wechat.png) | ![C](docs/product/C-wechat.png) |

青禾菜场示例来自原项目，数据为演示内容。可选工具使用 Node.js 22+，支持保存轮次、生成离线看稿板和检查透明素材。没有 Node.js 时仍可由助手按手册设计和评审。独立评审需要宿主支持子代理。

[界面工作流](modules/product/workflow.md) · [跨端选稿](modules/product/references/art-direction.md) · [素材处理](modules/product/references/assets.md) · [Product UI Design 许可](modules/product/LICENSE)

## Word 美化流程

需求分析 → DESIGN.md → 三套代表稿 → 自动择优 → Word 制作 → 设计师与模拟客户双评 → 按需返工 → 总监终审 → 交付

[内置工作流](modules/word/workflow.md) · [制作手册](modules/word/references/production.md) · [评审协议](modules/word/references/reviewer.md) · [初稿与终稿对比](docs/word/review.jpg)

## 自动评审怎么工作

- 同一题材先排三种不同构图，独立设计师选一份并说明理由。默认自动继续，用户明确要亲自选稿时停在样稿。
- 成稿经本机 WPS 或 Word 导出。设计师检查版面和配图，模拟客户检查用途和信息。任一项硬条件失败或任何一位低于门槛，助手按问题修改并重审。默认门槛为 90 分。
- 全新总监独立检查终稿。只有状态为 \`ACCEPTED\` 才报告独立验收通过。没有独立委派能力时只能做自查。模拟评审不代表客户签字。

## 美化前后对比

每组对比均由同一份内容排成两版 Word 后实际导出。场馆、访谈与数据均为虚构，仙鹤、茶园和太空配图由 AI 生成。点击图片可查看高清大图。

### 展览策划书 · 鹤归山海

[![展览策划书 · 鹤归山海美化前后对比](docs/word/crane.jpg)](docs/word/crane.jpg)

### 田野调查 · 一芽一叶，赶在雾散之前

[![田野调查 · 一芽一叶，赶在雾散之前美化前后对比](docs/word/tea.jpg)](docs/word/tea.jpg)

### 数据简报 · 深空观测年报

[![数据简报 · 深空观测年报美化前后对比](docs/word/space.jpg)](docs/word/space.jpg)

### 城市调研 · 滨河绿道骑行简报

[![城市调研 · 滨河绿道骑行简报美化前后对比](docs/word/before-after.png)](docs/word/before-after.png)

## 能做什么

- **整理原稿**　提取正文、表格内容和图片，校正照片方向，生成缩略图总览，方便选图。
- **统一视觉风格**　根据校徽、品牌色或文档主题选择配色，为封面、目录和正文分别设计满版背景。
- **编排图文**　为纯色背景的 Logo 抠图，给照片加圆角、白边和柔和阴影，将不同比例的照片等高排列，配上图注。
- **检查分页**　导出 PDF，生成每张最多六页的预览图，标记内容过少的页面，方便检查留白和跨页问题。

完整排版由 AI 助手按 [SKILL.md](./SKILL.md) 执行。仓库附带的 Python 工具可以单独处理素材和检查成稿。插画背景可自行提供，也可以让具备生图能力的助手生成。


## 其他设计任务

- 用 design-studio 为社区菜场设计微信小程序，先比较三个首页方案。
- 用 design-studio 给路演 PPT 做封面、正文和关键数据页，保留图表可编辑性。
- 用 design-studio 检查网页的首屏层级和手机端操作，只给修改建议。

[通用入口](SKILL.md) · [通用评审流程](references/studio-flow.md) · [安全说明](SECURITY.md)

本项目基于[花叔 Design](https://github.com/alchaincyf/huashu-design)与本地小程序设计工作流扩展，保留[原 MIT 许可](LICENSE)。原 word-beautifier 的工具、手册和示例已并入本仓库。
