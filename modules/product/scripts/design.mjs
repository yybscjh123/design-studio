// Design research stays in this round. No global profile, external catalogue or telemetry.
import { readFileSync, writeFileSync, existsSync, lstatSync, readdirSync } from 'node:fs'
import { dirname, basename, resolve, join } from 'node:path'
import { createHash } from 'node:crypto'
const sha = (x) => createHash('sha256').update(x).digest('hex')
const text = (v) => typeof v === 'string' && !!v.trim()
const check = (ok, msg) => {
  if (!ok) throw Error(msg)
}
const save = (file, v) => writeFileSync(file, JSON.stringify(v, null, 2) + '\n', { flag: 'wx' })
const load = (file) => JSON.parse(readFileSync(file, 'utf8'))
const axes = ['layout', 'visual', 'interaction']
// Classify the same task three ways. Keep prose for the design, keys for comparison.
const structure = {
  layout:
    'list grid split sequence detail board table calendar map canvas form article comparison stage',
  lead: 'product action question status evidence image search time place result story price progress',
  path: 'direct filter step drill compare edit browse configure search navigate select',
}
const keys = Object.keys(structure)
const options = Object.fromEntries(keys.map((k) => [k, structure[k].split(' ')]))
const fields = ['name', ...axes, 'tradeoff']
const normalize = (x) => x.toLowerCase().replace(/[\p{P}\p{Z}\s]/gu, '')
const cues = {
  shop: [
    '按规格对齐单价与库存，让同规格可以连选',
    '把一组真实商品的轮廓作为分类索引',
    '从用途组合起步，展开每个可替换项',
    '让交付时间决定可买清单，先看履约再挑货',
  ],
  book: [
    '把余量画进日历，选中日期就能选场次',
    '以地点为主轴，距离和时间并列比较',
    '让行程凭证随每次选择逐项成形',
    '从最近一个可用选项直接进入，保留改期入口',
  ],
  operate: [
    '并排放队列和当前对象，手机逐层返回',
    '从最急的异常进入，显示处理前后变化',
    '按操作频率组织固定工作区与临时检查器',
    '用状态流转组织待办，保留跨组搜索',
  ],
  read: [
    '让目录与正在读的段落互相定位',
    '用时间刻度组织事件，原始资料就近展开',
    '先看一个可验证的结论，再逐层查看依据',
    '以图注串起故事，正文补充镜头外的事实',
  ],
  persuade: [
    '让用户先试一个真实输入，结果领出行动',
    '以实物细节证明一项利益，留出文案负空间',
    '把使用前后置于同一标尺并允许切换',
    '从最关键的疑虑切入，由可核验的证据回答',
  ],
  explore: [
    '以空间位置安排对象，列表提供等效路径',
    '由一件代表作切入可连续浏览的序列',
    '用尺寸、材质或年代这类有意义的轴导航',
    '用成对对照取代无穷列表，保留已看对象',
  ],
}
const lenses = [
  '把编辑索引变成跳转入口',
  '用留白和尺度表现主次，不靠描边',
  '让产品材质限定颜色和光线',
  '用票据的信息对齐方式压缩重复内容',
  '把真实数据的轮廓用作视觉中心',
  '让多个物件共享同一基线和投影方向',
  '从最小屏幕的单手操作反推布局',
  '用一条连续路径表现进度与回退',
]
export function history(dir) {
  const parent = dirname(resolve(dir))
  if (basename(parent) !== 'design-drafts' || !existsSync(parent)) return []
  const recent = []
  for (const item of readdirSync(parent, { withFileTypes: true })) {
    if (!item.isDirectory() || item.name === basename(resolve(dir))) continue
    try {
      const file = join(parent, item.name, 'decision.json')
      if (!lstatSync(file).isFile() || lstatSync(file).size > 64000) continue
      const x = load(file)
      if (!x.digest || !x.selected || !text(x.recordedAt) || !text(x.feedback)) continue
      recent.push({
        round: item.name,
        at: x.recordedAt,
        choice: x.choice,
        feedback: x.feedback,
        axes: axes.map((a) => x.selected[a]),
        family: x.selected.family,
      })
    } catch {
      /* unrelated, missing or incomplete sibling */
    }
  }
  return recent.sort((a, b) => b.at.localeCompare(a.at)).slice(0, 8)
}
export function plan(dir, spec, mode) {
  check(Object.hasOwn(cues, mode), 'plan DIR shop|book|operate|read|persuade|explore')
  check([spec.title, spec.brief, spec.copy].every(text), 'Fill title, brief and copy before plan')
  const key = sha(
    JSON.stringify([spec.title, spec.brief, spec.target, basename(resolve(dir)), mode]),
  )
  const draw = (pool, index) => pool[parseInt(key.slice(index, index + 4), 16) % pool.length]
  const mixed = [...lenses]
  const candidates = ['craft', 'craft', 'reference', 'reference', 'wild', 'wild'].map(
    (source, i) => {
      const cue =
        i < 2
          ? cues[mode][(parseInt(key[0], 16) + i) % 4]
          : i < 4
            ? '实看同媒介案例，记录出处、一个测量值与可借的机制。无参考写明假设。'
            : draw(mixed, 4 * i)
      if (i >= 4) mixed.splice(mixed.indexOf(cue), 1)
      return {
        source,
        cue,
        structure: { layout: '', lead: '', path: '' },
        evidence: '',
        family: '',
        name: '',
        layout: '',
        visual: '',
        interaction: '',
        tradeoff: '',
        fit: 0,
      }
    },
  )
  const file = join(dir, 'exploration.json')
  save(file, { version: 2, options, mode, seed: key.slice(0, 12), candidates })
  return {
    file,
    history: history(dir),
    next: 'Write DESIGN.md, then complete six cards. Set fit to 1–5 based on the task.',
  }
}
export function shortlist(dir, spec, validate) {
  const file = join(dir, 'brief.json')
  check(lstatSync(file).isFile() && !existsSync(join(dir, 'review.json')), 'Start a fresh round')
  const design = readFileSync(join(dir, 'DESIGN.md'), 'utf8')
  check(text(design), 'Write the product constraints first')
  const { version = 1, mode, candidates: c } = load(join(dir, 'exploration.json'))
  check(
    Array.isArray(c) && c.length === 6 && Object.hasOwn(cues, mode),
    'Expected six cards and a valid mode',
  )
  check(version === 1 || version === 2, 'Unsupported exploration version')
  const structured = version === 2 || c.some((d) => d?.structure !== undefined)
  const recent = history(dir)
    .map((x) => x.family)
    .filter(text)
    .map(normalize)
  for (const [i, d] of c.entries()) {
    if (structured)
      check(
        keys.every((k) => options[k].includes(d?.structure?.[k])),
        'Use one listed structure value per axis on card ' + (i + 1),
      )
    check(
      d.source === ['craft', 'reference', 'wild'][Math.floor(i / 2)] &&
        [...fields, 'family', 'evidence'].every((k) => text(d[k]) && normalize(d[k])) &&
        Number.isInteger(d.fit) &&
        d.fit >= 1 &&
        d.fit <= 5,
      'Complete card ' + (i + 1) + ' including evidence, family and fit 1–5',
    )
  }
  check(new Set(c.map((d) => normalize(d.name))).size === 6, 'Give each concept a distinct name')
  const sets = []
  for (let i = 0; i < 4; i++)
    for (let j = i + 1; j < 5; j++)
      for (let k = j + 1; k < 6; k++) {
        const group = [c[i], c[j], c[k]]
        const pairs = [
          [0, 1],
          [0, 2],
          [1, 2],
        ].map(
          ([x, y]) => axes.filter((a) => normalize(group[x][a]) !== normalize(group[y][a])).length,
        )
        if (
          structured &&
          group.some((a, i) =>
            group
              .slice(i + 1)
              .some((b) => keys.filter((k) => a.structure[k] !== b.structure[k]).length < 2),
          )
        )
          continue
        if (Math.min(...pairs) < 2 || group.some((d) => d.fit < 3)) continue
        const families = group.map((d) => normalize(d.family))
        const score =
          group.reduce((n, d) => n + d.fit * 3, 0) +
          new Set(families).size * 2 +
          new Set(group.map((d) => d.source)).size +
          pairs.reduce((a, b) => a + b) -
          families.filter((f) => recent.includes(f)).length * 2
        sets.push({ score, group })
      }
  check(sets.length, 'No viable trio. Rework weak or near-identical cards.')
  const { group, score } = sets.sort((a, b) => b.score - a.score)[0]
  const directions = group.map((d, i) => ({
    id: 'ABC'[i],
    ...(structured ? { structure: d.structure } : {}),
    ...Object.fromEntries([...fields, 'family'].map((k) => [k, d[k]])),
  }))
  const next = { ...spec, directions, mode }
  validate(next)
  writeFileSync(file, JSON.stringify(next, null, 2) + '\n')
  return {
    directions,
    score,
    alternates: c.filter((d) => !group.includes(d)).map((d) => d.name),
    next: 'Check actual semantic differences before rendering. Rework and rerun if needed.',
  }
}
export function proof(dir, stage, platform, note, info) {
  check(text(note), 'Supply an observation, change and recheck result')
  const file = join(dir, stage + '-' + platform + '.json')
  save(file, { stage, platform, note, image: info.file, digest: info.digest })
  return file
}
export function verifyProof(dir, stage, platform, info) {
  const file = join(dir, stage + '-' + platform + '.json')
  const row = load(file)
  check(
    row.stage === stage &&
      row.platform === platform &&
      text(row.note) &&
      row.image === info.file &&
      row.digest === info.digest,
    'Recheck changed evidence: ' + file,
  )
  return row
}
