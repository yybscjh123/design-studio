# 主题色盘与 AI 满版背景 Prompt 模板库

接稿第一步：**先定赛道与主题色，再生成 3 张无文字满版底图，最后全篇严格锁死同一色系**（全篇只用 1 套主辅色 + 1 个点睛色，绝不五颜六色大杂烩）。

---

## 一、六大高频赛道主题色盘

| 赛道场景 | 主色 (Primary) | 辅色 (Secondary) | 点睛色 (Accent) | 浅底/虚线色 | 视觉意象关键词 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. 医学 / 生命科学 / 生物信息**（如哈医大生信） | 深海医大蓝 `#0B4EA2` | 科技生物青 `#0E9AA7` | 生命翠绿 `#159B56` / 鎏金 `#D49A3A` | 冰雾 `#EFF8FC` / 薄荷 `#EDF9F3` | 晶莹蓝绿 DNA 双螺旋、分子微球、欧式学府剪影、丝绸流线波浪 |
| **2. 生态环保 / 乡村振兴 / 农林茶旅**（参考《废纺新生》《数字滇茗》） | 森林深绿 `#165E3B` | 青翠草绿 `#2E9E62` | 暖麦金 `#C9953B` | 淡竹青 `#EEF7F1` / 浅草虚线 `#8AD1A8` | 水彩青山梯田、生态绿叶光影、流动绿白波浪带、自然微光 |
| **3. 国潮非遗 / 文旅研学 / 历史人文**（参考《巴国遗韵》《千年越韵》） | 墨青/黛青 `#1A4B5C` | 宣纸暖棕 `#8B5E34` | 朱砂红 `#B83B2A` / 鎏金 `#C49342` | 宣纸米黄 `#FAF5E9` / 浅墨金 `#DEC496` | 淡彩宣纸纹理、青绿山水远景、古建筑飞檐剪影、云纹水墨留白 |
| **4. 党建团建 / 红色宣讲 / 社会实践 / 红旅赛道**（参考《会理石榴》） | 党旗正红 `#B81D24` | 炽烈暖红 `#D94136` | 荣耀金 `#D49A3A` | 暖玉浅红 `#FDF4F2` / 浅金线 `#E8C284` | 丝绸飘扬红绸波浪、祥云晨曦、温暖金光粒子、城市/纪念碑剪影 |
| **5. 人工智能 / 硬核科创 / 互联网+ / 职业规划**（参考《微摊经济》） | 极客深蓝 `#0F3878` | 电光天青 `#1B8EE6` | 活力橙/琥珀 `#E8852C` | 雾蓝 `#F0F6FC` / 细格线 `#BDD7F0` | 极简科技几何网格、立体发光数据流、半透明玻璃波浪、现代建筑剪影 |
| **6. 学术科研 / 金融商科 / 极简高端年报** | 学院藏蓝 `#102A4C` | 石板青 `#2B6B7C` | 典雅香槟金 `#B88A44` | 冰灰白 `#F4F7FA` / 暖象牙 `#FAF7F0` | 极简建筑几何线条、柔和渐层光晕、克制留白、精细发丝线 |

> **官方 Logo 优先原则**：若用户上传了校徽、院徽或企业 Logo，优先吸取 Logo 中的 2 个核心品牌色作为主色与辅色，天然形成浑然一体的官方质感。

---

## 二、三套满版 A4 背景标准 Prompt 模板（严格无文字）

调用 `image-generator` 时，将 `{THEME_DESC}`、`{PALETTE}`、`{MOTIF}` 替换为上方对应赛道参数，**保留全部构图比例与 STRICT NEGATIVE RULES**。

### 1. 封面满版底图（A4 竖版 `2:3`）
```text
Generate a stunning, ultra-high-aesthetic vertical A4 magazine/award-winning Chinese dossier COVER background artwork (aspect ratio 2:3, vertical portrait).
Theme: {THEME_DESC}.
Color palette: {PALETTE}, luminous mist-white top canvas, delicate champagne gold light accents.
Composition (CRITICAL):
- TOP 42% of the canvas MUST be clean, airy, bright luminous mist-white to ultra-pale tinted watercolor gradient with very faint bokeh and tiny floating light particles, keeping generous uncluttered breathing space for overlaid title typography and official emblems.
- MIDDLE-LOWER 45% of the canvas: breathtaking modern Chinese editorial illustration — {MOTIF}, intertwined with flowing translucent watercolor silk ribbons and atmospheric soft sunlight.
- BOTTOM 13% of the canvas: sleek layered sweeping curved wave ribbons framing the bottom edge harmoniously.
Style: Award-winning editorial poster design, luminous, fresh, vibrant, ultra-clean, museum quality.
STRICT NEGATIVE RULES: ABSOLUTELY NO TEXT, NO LETTERS, NO NUMBERS, NO CHINESE CHARACTERS, NO LOGOS, NO WATERMARKS anywhere in the image. Pure visual artwork only.
```

### 2. 目录满版底图（A4 竖版 `2:3`）
```text
Generate a refined vertical A4 editorial TABLE OF CONTENTS background artwork (aspect ratio 2:3, vertical portrait) matching {THEME_DESC}.
Color palette: Soft pearl mist-white, {PALETTE}.
Composition (CRITICAL):
- LEFT 34% vertical edge: graceful organic curved watercolor wave layers and subtle {MOTIF} rising vertically with soft luminous bokeh, framing the left margin elegantly.
- RIGHT 66% of the canvas: ultra-clean, bright, uncluttered soft pearl-white smooth surface so overlaid dark typography and colored pills remain 100% crisp and legible.
- TOP-RIGHT corner: very light airy watercolor splash accent.
- BOTTOM 12%: elegant sweeping multi-layered curved wave ribbon fading gently across the bottom edge.
Style: High-end Chinese award-winning graphic brochure layout background, airy and modern.
STRICT NEGATIVE RULES: ABSOLUTELY NO TEXT, NO LETTERS, NO NUMBERS, NO CHINESE CHARACTERS, NO LOGOS, NO WATERMARKS, NO BOXES OR MOCK UI. Pure decorative background artwork only.
```

### 3. 正文通用满版底纸（A4 竖版 `2:3`）
```text
Generate a super-clean, refined vertical A4 INNER PAGE STATIONERY background (aspect ratio 2:3, vertical portrait) for {THEME_DESC}.
Color palette: Ultra-bright airy mist white (#F8FCFE) across the center 82%, framed delicately by {PALETTE} translucent silk wave accents ONLY along the very top 9% and very bottom 9% edges.
Composition (CRITICAL):
- TOP 9% strip: sleek, delicate, light-weight flowing curved translucent wave ribbons along the upper border.
- CENTER 82% reading canvas: 98% bright clean soft mist paper texture — VERY CLEAN AND UNCLUTTERED so dense paragraphs, tables, and photos placed on top remain effortlessly legible! Only barely-visible (3-5% opacity) faint geometric or botanical wisps on far outer edges.
- BOTTOM 9% strip: matching graceful sweeping multi-layered curved wave ribbon anchoring the foot symmetrically with a gentle dip in the center for a page number badge.
Style: Premium modern editorial stationery, fresh, airy, crisp, never muddy or cluttered.
STRICT NEGATIVE RULES: ABSOLUTELY NO TEXT, NO LETTERS, NO NUMBERS, NO CHINESE CHARACTERS, NO LOGOS, NO WATERMARKS. Pure clean page frame background only.
```
