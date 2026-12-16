# Word 设计与交付

先定位当前 SKILL.md 所在目录下的 modules/word，所有脚本和 references 路径相对于此目录，项目、素材和输出使用绝对路径。优先复用支持 Python 3.10+ 的已有环境。首次运行用 python scripts/word_kit.py --help 和制作手册末尾的导入命令核验依赖。缺包时由助手在项目工作目录执行 python -m venv .word-env，使用该环境的 Python 执行 -m pip install -r requirements.txt（将清单换成模块内的绝对路径），并在后续命令中沿用。无需安装另一个 Skill 或修改路由。实机导出需 Windows 桌面版 Word 或 WPS，缺少时如实说明未验证项。


无论从 design-studio 路由还是直接调用，本文件都是唯一主流程。当前代理负责主动执行直到交付，脚本负责记录、校验与分发任务。不要递归调用另一个 Skill 或在样稿完成后默认等用户选。只做诊断、格式转换或指定局部修正时遵守原范围。用户明确要求亲自选稿或只看样稿时遵从，不把自动选择冒充用户确认。

用本模块目录下的脚本，示例用 P 代表本次文档的独立工作目录，命令行按实际路径替换。保留原稿。多文档逐份走完整流程。复用项目先运行 `python scripts/gates.py status P`，按已有状态继续。执行环境需能读图、操作文件并委派独立评审。缺少条件时完成可行部分并说明限制，不能编造评审或声称已通过。

## 1. 需求与规范

读原文和指定素材，核对受众、用途、审美、品牌、内容约束、打印尺寸及编辑要求。优先采用用户明确偏好。按 [立项示例](references/brief.json) 写 P/brief.json，媒介固定 word。把每类页面的首读信息、字号、留白、配图策略、可编辑对象和事实核验方法写具体。执行 `python scripts/gates.py init P P/brief.json`。读回 DESIGN.md 和 .design-review/gates.json，补足已有规范，不覆盖旧项目。默认 90 分，各项硬条件单独生效。

## 2. 三案与自动择优

使用同一批真实文字、数字和页面尺寸。按 [制作手册](references/production.md) 做 A、B、C 三套有实质区别的 Word 代表稿。至少改变构图、阅读路径或图文关系中的两项。多页项目覆盖封面、密集正文和关键数据页。逐案实机导出，先自查遮挡、缺字和数据，再按相同尺度生成每案一张图，多页拼成一张。保留原样稿别覆盖。

```text
python scripts/gates.py seal P --phase sample --artifact A.pdf B.pdf C.pdf --render A.png B.png C.png --reference 原稿.docx
```

按下文评审协议发给新的 designer。通过后读取自动生成的 direction-approved.md，按入选稿和评语深化。不能用另两案的优点替换用户指定的元素。

## 3. 制作与实测

按已选构图制作整份文档，正文和标题保持原生可编辑，按需采用 Word 图表、嵌入数据、页码域和分节。逐页检查原文、单位、目录、图注、字号、孤行与图文事实。每轮使用新目录。替换下例的正文起始页，按 1 起算。命令仅用于新生成的输出路径。

```text
python scripts/word_kit.py audit 定稿.docx 定稿.pdf 本轮预览 --first-body 1 --proof 核验.json
python scripts/gates.py seal P --phase full --artifact 定稿.docx 定稿.pdf --render 页面1.png 页面2.png --proof 核验.json --reference 原稿.docx
```

传入本轮全部实际预览图和额外实测证据。audit 检查分页线索、原生文字节点、内存副本写入重开和图表部件清单。另用实际页面和原始数据核对图表缓存与工作簿、图像裁切及内容完整性。需要大图时用 PyMuPDF 按页渲染。不要把脚本成功当作审美通过。

## 4. 评审、自动返工和交付

- 每次 seal 后，按脚本打印的任务路径调用全新独立子代理（支持时使用 spawn_agent，fork_turns="none"）。只给 [评审手册](references/reviewer.md) 和对应角色的 task.json 绝对路径。样稿一位设计师，全稿必须用不同的 designer 和 client 各自只读检查同一版本。client 模拟读者，不代表真实客户。
- 每份返回 JSON 原样保存，仅补 agent 为真实任务 ID 或路径。逐份执行 `python scripts/gates.py review P 报告.json`。格式错误让原评审补正。REVIEW 按提示继续。SAMPLE_OK 自动进入制作。
- REWORK 立即读本轮 rework.json，按页修改源文件并记录原因、改动和前后预览。重新导出、核对受影响页及相邻页，同一阶段重新 seal，派新评委。终审退回时从 full 重跑。连续两轮无改善进入 RETHINK，调整设计策略，用 --rethink 说明取舍。换策略仍停滞则保留最佳可用稿并说明缺口，不降低门槛。
- FINAL_REVIEW 必须另派新 director，禁止透露以往评语。收到报告同样提交 review。只有 `python scripts/gates.py status P` 返回 ACCEPTED 才可声称独立验收通过。交付已核验的 DOCX 与 PDF，按要求附预览，评审档案留在工作目录。
