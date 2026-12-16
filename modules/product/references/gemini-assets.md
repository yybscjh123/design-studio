# 可选的 Gemini 图像接口

用户选择 Gemini API，且任务需要真实透明 RGBA、同画布分层、蒙版或可编辑活字时查阅本页。模型功能随入口而异，先用实际工具验证能否导出所需格式。支持时可用 Gemini 或 Flow 直接出图，再用本地素材检查。 [Nano Banana 3 官方提示词指南](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-nano-banana) · [Gemini API 图像文档](https://ai.google.dev/gemini-api/docs/image-generation)

## 工具选择

- 透明对象指定原生 PNG Alpha，明确是否含柔和接触阴影。画布里只定义对象与透明边缘，预览棋盘格留给工具。带柔影、玻璃和细茎时检查浅底、深底与原场景。
- 同画布分层按用途逐个命名背景和透明前景，写清保持位置、比例和补全遮挡。接口支持时使用高思考等级。出图后先测尺寸和 Alpha，再对照母版。角色部件或需要逐帧使用的元素另查对位。
- 可编辑海报才请求含活字的 SVG。逐条给定文案、字体、角色及色值。核对文字是否仍是文本节点、哪些元素嵌入位图、字体回退以及最终渲染。生成的 SVG 原件先作为文本检查，预览用独立的 PNG。
- 框定保留区用与源画布同尺寸的二值 PNG 蒙版，白色是待修改区域，黑色保护。对照原图检查旧阴影与保留区。放大只在母版定稿后按需执行，对应入口的纯超分操作使用已确认的图像。

## 本地接口示例

`S` 是 `scripts/assets.mjs`，`D` 是工作轮次。Node 22+，像素检查用 Chromium，可设 `CHROME_PATH`。下例的 `preview` 检查请求参数，不联网、不写结果。输出会显示简报和本地路径。实际获准用 API 时换成 `send`，从环境变量 `GEMINI_API_KEY` 取凭据。每条会独立请求，使用新输出目录并只传获准的来源。

```sh
node "$S" preview asset "$D/item" 1:1 1K "完整主体，左上光，透明留边"
node "$S" preview cutout "$D/cutout" 1:1 1K "只提取左边物件与细茎" "$D/master.png"
node "$S" preview edit "$D/item-v2" 1:1 2K "仅换材质，保留轮廓与透明度" "$D/item/asset.png"
node "$S" preview layers "$D/planes" 16:9 2K "补全背景，拆出同位的主体与近景" "$D/master.png"
node "$S" preview scene "$D/scene" 16:9 2K "按参考角色生成场景，留出标题区域" "$D/subject.png" "$D/style.jpg" "$D/layout.png"
node "$S" preview mask "$D/repair" auto 2K "仅替换蒙版内物件，保留画布" "$D/base.png" "$D/mask.png"
node "$S" preview svg "$D/poster" 3:4 2K "标题为「周末市集」，字号和图层可编辑" "$D/master.png"
```

本脚本接受 PNG 或 JPEG 参考，透明图编辑与蒙版使用 PNG。输入画幅选与原图匹配的受支持比例。参考图总计最多 14 MiB，`scene` 最多三张，其余操作按上述角色上传。`layers` 只读一张源图，收 3–6 张同尺寸 PNG，底层应不透明、其余应具备实际透明区域。`svg` 分别保留原始 SVG 文本和栅格预览。原始 SVG 不进入预览页。`manifest.json` 记录图像、来源、体积、Alpha、边界与可用的对照结果。接口返回限流或权限错误时保留现有素材，按实际可用的路径继续。
