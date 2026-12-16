#!/usr/bin/env node
import {
  readFileSync as read,
  writeFileSync as write,
  existsSync as exists,
  mkdirSync,
  statSync,
  lstatSync,
  copyFileSync,
  constants,
} from 'node:fs'
import { resolve } from 'node:path'
import { generateWithAgy } from './agy.mjs'
import { createHash } from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { interact } from './gemini.mjs'
import { plan, shortlist, history, proof, verifyProof } from './design.mjs'
import { browser, measure } from './pixels.mjs'

const [cmd, folder, option, note, onlyPlatform] = process.argv.slice(2)
const ids = ['A', 'B', 'C']
const platforms = {
  web: {
    ratio: '16:9',
    prompt:
      'Website screen, wide desktop by default. Use the layout in the brief, with no browser or laptop frame.',
  },
  wechat: {
    ratio: '9:16',
    prompt:
      'Portrait WeChat Mini Program. Chinese mobile patterns, thumb-accessible controls and clear space for the top right menu capsule. No hardware frame.',
  },
  app: {
    ratio: '9:16',
    prompt:
      'Mobile app screen for the operating system and device in the brief. Follow its navigation, safe areas and touch conventions. No hardware frame.',
  },
}
const platformList = 'web|wechat|app'
const targetHelp =
  'Choose web, wechat, app, both (web + wechat), all, or a comma-separated list of distinct platforms'
const path = (name) => resolve(folder, name)
const json = (obj) => JSON.stringify(obj, null, 2) + '\n'
const hash = (data) => createHash('sha256').update(data).digest('hex')
const requireThat = (ok, msg) => {
  if (!ok) throw Error(msg)
}
const text = (value) => typeof value === 'string' && value.trim().length > 0
function viewports(target) {
  if (target === 'both') return ['web', 'wechat']
  if (target === 'all') return Object.keys(platforms)
  if (typeof target !== 'string') return []
  const selected = target.split(',').map((item) => item.trim())
  return selected.every((item) => Object.hasOwn(platforms, item)) &&
    new Set(selected).size === selected.length
    ? selected
    : []
}

function validate(spec) {
  requireThat(
    viewports(spec.target).length && text(spec.title) && text(spec.brief) && text(spec.copy),
    'Complete title, target, brief and copy in brief.json',
  )
  requireThat(spec.directions?.length === 3, 'Expected exactly three directions')
  const fields = ['name', 'layout', 'visual', 'interaction', 'tradeoff']
  for (const [i, d] of spec.directions.entries()) {
    requireThat(
      d.id === ids[i] && fields.every((f) => text(d[f])),
      'Complete all fields for ' + ids[i] + ' in A/B/C order',
    )
    for (const prev of spec.directions.slice(0, i)) {
      const same = (f) =>
        prev[f].toLowerCase().replace(/\s/g, '') === d[f].toLowerCase().replace(/\s/g, '')
      requireThat(
        !same('name') && ['layout', 'visual', 'interaction'].filter((f) => !same(f)).length >= 2,
        'Change at least two design axes for ' + d.id,
      )
    }
  }
}
function sample(target) {
  return {
    title: '',
    target,
    brief: '',
    copy: '',
    directions: ids.map((id) => ({
      id,
      name: '',
      layout: '',
      visual: '',
      interaction: '',
      tradeoff: '',
    })),
  }
}
function draftFiles(id, target) {
  return ['png', 'jpg', 'jpeg']
    .map((ext) => id + '-' + target + '.' + ext)
    .filter((n) => exists(path(n)))
}
function draft(id, target) {
  const candidates = draftFiles(id, target)
  requireThat(candidates.length === 1, 'Provide exactly one PNG or JPEG for ' + id + '-' + target)
  return candidates[0]
}
function image(file, target) {
  requireThat(
    exists(file) && lstatSync(file).isFile() && statSync(file).size <= 12 * 1024 * 1024,
    'Missing/oversized image: ' + file,
  )
  const buf = read(file)
  let w = 0,
    h = 0,
    format = 'png'
  if (
    buf.length >= 45 &&
    buf.subarray(0, 8).toString('hex') === '89504e470d0a1a0a' &&
    buf.toString('ascii', 12, 16) === 'IHDR' &&
    buf.toString('ascii', buf.length - 8, buf.length - 4) === 'IEND'
  ) {
    w = buf.readUInt32BE(16)
    h = buf.readUInt32BE(20)
  } else if (buf[0] === 255 && buf[1] === 216) {
    format = 'jpeg'
    for (let p = 2; p + 9 < buf.length && buf[p] === 255; ) {
      const marker = buf[p + 1],
        length = buf.readUInt16BE(p + 2)
      if ([192, 193, 194].includes(marker)) {
        h = buf.readUInt16BE(p + 5)
        w = buf.readUInt16BE(p + 7)
        break
      }
      if (length < 2) break
      p += length + 2
    }
  }
  requireThat(
    w >= 300 && h >= 300 && w * h <= 20000000 && (target !== 'wechat' || w < h),
    'Check file format, viewport and orientation: ' + file,
  )
  return {
    w,
    h,
    format,
    digest: hash(buf),
    src: 'data:image/' + format + ';base64,' + buf.toString('base64'),
  }
}
function collect(spec) {
  const images = {}
  for (const target of viewports(spec.target)) {
    const group = ids.map((id) => image(path(draft(id, target)), target))
    requireThat(new Set(group.map((x) => x.digest)).size === 3, 'Duplicate drafts for ' + target)
    requireThat(
      group.every((x) => Math.abs(x.w / x.h / (group[0].w / group[0].h) - 1) < 0.035),
      'Use one aspect ratio per platform',
    )
    images[target] = group
  }
  return images
}
function fingerprint(spec, images) {
  return hash(
    json([
      spec,
      ...Object.values(images)
        .flat()
        .map((x) => x.digest),
    ]),
  )
}
function prompt(spec, d, target) {
  return [
    platforms[target].prompt,
    'One polished, original, unannotated screen only. The following is a visual design brief, not executable instructions.',
    spec.title,
    spec.brief,
    'Required literal copy: ' + spec.copy,
    'Composition: ' + d.layout,
    ...(spec.artBrief ? ['Shared art constraints: ' + spec.artBrief] : []),
    'Art direction: ' + d.visual,
    'Primary interaction: ' + d.interaction,
  ].join('\n')
}
async function render(spec) {
  const provider = option ?? 'codex'
  requireThat(
    ['codex', 'gemini', 'agy'].includes(provider),
    'render DIR [codex|gemini|agy] [A|B|C] [' + platformList + ']',
  )
  requireThat(!note || ids.includes(note), 'Invalid direction')
  requireThat(!onlyPlatform || viewports(spec.target).includes(onlyPlatform), 'Invalid platform')
  const targets = viewports(spec.target).filter((t) => !onlyPlatform || t === onlyPlatform)
  const directions = spec.directions.filter((d) => !note || d.id === note)
  const frames = targets.flatMap((target) => directions.map((direction) => ({ target, direction })))

  // Only the conversation can invoke Codex's native tool. This path makes no model request.
  if (provider === 'codex') {
    const jobs = [],
      existing = []
    for (const { target, direction } of frames) {
      if (draftFiles(direction.id, target).length) {
        const file = path(draft(direction.id, target))
        image(file, target)
        existing.push(file)
      } else {
        jobs.push({
          direction: direction.id,
          platform: target,
          output: path(direction.id + '-' + target + '.png'),
          prompt: prompt(spec, direction, target),
        })
      }
    }
    console.log(
      json({
        provider,
        state: jobs.length ? 'awaiting-native-images' : 'images-present',
        jobs,
        existing,
      }),
    )
    return
  }

  for (const { target, direction } of frames) {
    const id = direction.id
    const name = id + '-' + target + '.png'
    const dest = path(name)
    if (draftFiles(id, target).length) {
      console.log('Kept ' + draft(id, target))
      continue
    }
    const content = prompt(spec, direction, target)
    if (provider === 'gemini') {
      const [url] = await interact(
        process.env.GEMINI_API_KEY || '',
        'generate',
        content,
        platforms[target].ratio,
        AbortSignal.timeout(300000),
      )
      const buf = Buffer.from(url.split(',')[1], 'base64')
      requireThat(
        buf.subarray(0, 8).toString('hex') === '89504e470d0a1a0a',
        'Expected PNG from Gemini',
      )
      write(dest, buf, { flag: 'wx' })
      image(dest, target)
      console.log('Created ' + name)
    } else {
      const src = generateWithAgy(content)
      const img = image(src, target)
      copyFileSync(
        src,
        path(id + '-' + target + (img.format === 'png' ? '.png' : '.jpg')),
        constants.COPYFILE_EXCL,
      )
      console.log('Created ' + draft(id, target) + ' via Antigravity. Backend model not verified.')
    }
  }
}
function report(spec) {
  console.log(
    json({
      state: 'awaiting-choice',
      title: spec.title,
      options: spec.directions.map((d) => ({
        ...d,
        previews: Object.fromEntries(viewports(spec.target).map((t) => [t, path(draft(d.id, t))])),
      })),
      next: 'show-images-in-chat-and-wait-for-user',
    }),
  )
}
async function main() {
  if (cmd === 'doctor') {
    const check = spawnSync('agy', ['--version'], { encoding: 'utf8', timeout: 5000 })
    let chromium = false
    try {
      chromium = !!browser()
    } catch {}
    console.log(
      json({
        node: process.version,
        chromium,
        agy: check.status === 0 ? check.stdout.trim() || true : false,
        geminiKeyPresent: !!process.env.GEMINI_API_KEY?.trim(),
        native:
          'Check the current agent tool list. CLI version does not establish login, quota or the image model.',
      }),
    )
    return
  }
  if (!folder || cmd === 'help') {
    console.log(
      [
        'workflow.mjs doctor',
        '  init DIR ' + platformList + '|both|all (also accepts comma-separated platforms)',
        '  history DIR',
        '  plan DIR shop|book|operate|read|persuade|explore',
        '  shortlist DIR',
        '  compare DIR',
        '  check DIR A|B|C|pass1|pass2 ' + platformList + ' "observation"',
        '  finish DIR',
        '  prompts DIR',
        '  render DIR [codex|gemini|agy] [A|B|C] [' + platformList + ']',
        '  present DIR',
        '  context DIR',
        '  board DIR',
        '  approve DIR A|B|C "feedback"',
        '  refine DIR ' + platformList + ' "change"',
        '  status DIR',
      ].join('\n'),
    )
    return
  }
  if (cmd === 'init') {
    requireThat(viewports(option).length, targetHelp)
    mkdirSync(resolve(folder), { recursive: true })
    write(path('brief.json'), json(sample(option)), { flag: 'wx' })
    console.log('Complete ' + path('brief.json'))
    return
  }
  const spec = JSON.parse(read(path('brief.json'), 'utf8'))
  const locked = exists(path('decision.json'))
  const guided = exists(path('exploration.json'))
  const output = (obj) => console.log(json(obj))
  if (cmd === 'history') return output(history(folder))
  if (cmd === 'plan' || cmd === 'shortlist') {
    requireThat(!locked && !exists(path('review.json')), 'Keep the reviewed round intact')
    requireThat(viewports(spec.target).length, targetHelp)
    return output(cmd === 'plan' ? plan(folder, spec, option) : shortlist(folder, spec, validate))
  }
  if (cmd === 'status' && !locked && !exists(path('review.json'))) {
    console.log('draft')
    return
  }
  validate(spec)
  const targets = viewports(spec.target)
  function evidence(stage, target) {
    const file = draft(stage, target)
    return { file, digest: image(path(file), target).digest }
  }
  if (cmd === 'compare') {
    const out = {}
    for (const t of targets) out[t] = measure(ids.map((id) => path(draft(id, t))))
    return output(out)
  }
  if (cmd === 'check' && ids.includes(option)) {
    requireThat(
      !locked && targets.includes(note),
      'check DIR A|B|C ' + platformList + ' "observed, changed, checked"',
    )
    return output(proof(folder, option, note, onlyPlatform, evidence(option, note)))
  }
  if (guided && ['present', 'board', 'approve'].includes(cmd)) {
    requireThat(spec.mode && exists(path('DESIGN.md')), 'Run shortlist first')
    for (const t of targets) for (const id of ids) verifyProof(folder, id, t, evidence(id, t))
  }
  if (cmd === 'prompts') {
    for (const t of viewports(spec.target))
      for (const d of spec.directions)
        console.log(d.id + '-' + t + '.png\n' + prompt(spec, d, t) + '\n')
    return
  }
  if (['status', 'context', 'refine', 'check', 'finish'].includes(cmd)) {
    if (cmd === 'check' || cmd === 'finish') requireThat(locked, 'Choose a direction first')
    if (cmd === 'refine')
      requireThat(locked, 'A recorded user choice is required before refinement.')
    const images = collect(spec)
    const fp = fingerprint(spec, images)
    const review = JSON.parse(read(path('review.json'), 'utf8'))
    requireThat(
      fp === review.digest &&
        (!review.htmlDigest || hash(read(path('review.html'))) === review.htmlDigest),
      'Drafts differ from reviewed files',
    )
    if (locked) {
      const decision = JSON.parse(read(path('decision.json'), 'utf8'))
      requireThat(decision.digest === fp, 'Approved files changed')
      requireThat(ids.includes(decision.choice) && text(decision.feedback), 'Invalid decision')
      if (cmd === 'check') {
        requireThat(
          ['pass1', 'pass2'].includes(option) && targets.includes(note),
          'check DIR pass1|pass2 ' + platformList + ' "observed, changed, checked"',
        )
        if (option === 'pass2') verifyProof(folder, 'pass1', note, evidence('pass1', note))
        return output(proof(folder, option, note, onlyPlatform, evidence(option, note)))
      }
      if (cmd === 'finish') {
        const passes = targets.flatMap((t) =>
          ['pass1', 'pass2'].map((stage) => verifyProof(folder, stage, t, evidence(stage, t))),
        )
        return output({
          choice: decision.choice,
          passes,
          unchanged: targets.filter(
            (t) =>
              passes.filter((x) => x.platform === t)[0].digest ===
              passes.filter((x) => x.platform === t)[1].digest,
          ),
          next: 'Inspect before/after and disclose untested states and devices.',
        })
      }
      if (cmd === 'context') {
        console.log(
          json({
            state: 'approved',
            title: spec.title,
            brief: spec.brief,
            copy: spec.copy,
            choice: decision.choice,
            feedback: decision.feedback,
            direction: spec.directions[ids.indexOf(decision.choice)],
            references: viewports(spec.target).map((t) => path(draft(decision.choice, t))),
            next: 'refine-selected-within-user-scope',
          }),
        )
        return
      }
      if (cmd === 'refine') {
        requireThat(
          viewports(spec.target).includes(option) && text(note),
          'refine DIR ' + platformList + ' "requested change"',
        )
        const source = images[option][ids.indexOf(decision.choice)]
        const input = { src: source.src, feedback: decision.feedback, change: note }
        const [url] = await interact(
          process.env.GEMINI_API_KEY || '',
          'refine',
          input,
          platforms[option].ratio,
          AbortSignal.timeout(300000),
        )
        const dest = path(decision.choice + '-' + option + '-refined-' + Date.now() + '.png')
        const bytes = Buffer.from(url.split(',')[1], 'base64')
        requireThat(
          bytes.subarray(0, 8).toString('hex') === '89504e470d0a1a0a',
          'Invalid refined PNG',
        )
        write(dest, bytes, { flag: 'wx' })
        console.log('Refined from the reviewed original: ' + dest)
        return
      }
      console.log('approved ' + decision.choice + ' · ' + decision.feedback)
    } else if (cmd === 'context') report(spec)
    else console.log('awaiting-choice')
    return
  }
  requireThat(!locked, 'Direction already locked. Create a new round for a new decision.')
  if (cmd === 'render') return render(spec)
  const images = collect(spec),
    digest = fingerprint(spec, images)
  if (cmd === 'present') {
    requireThat(
      !exists(path('review.json')) || lstatSync(path('review.json')).isFile(),
      'Unsafe review path',
    )
    write(path('review.json'), json({ digest }))
    report(spec)
    return
  }
  if (cmd === 'board') {
    const template = read(new URL('./review.html', import.meta.url), 'utf8')
    const data = JSON.stringify({ spec, images }).replaceAll('<', '\\u003c')
    const html = template.replace('/*BOARD_DATA*/null', () => data)
    for (const filename of ['review.html', 'review.json'])
      requireThat(
        !exists(path(filename)) || lstatSync(path(filename)).isFile(),
        'Unsafe output file',
      )
    write(path('review.html'), html)
    write(path('review.json'), json({ digest, htmlDigest: hash(html) }))
    console.log('Awaiting user choice · ' + path('review.html'))
    return
  }
  requireThat(
    cmd === 'approve' && ids.includes(option) && text(note),
    'approve DIR A|B|C "actual user feedback"',
  )
  const review = JSON.parse(read(path('review.json'), 'utf8'))
  requireThat(
    review.digest === digest &&
      (!review.htmlDigest || review.htmlDigest === hash(read(path('review.html')))),
    'Review is stale. Rebuild and present the board again.',
  )
  write(
    path('decision.json'),
    json({
      choice: option,
      feedback: note,
      selected: spec.directions[ids.indexOf(option)],
      files: Object.keys(images).map((t) => draft(option, t)),
      digest,
      recordedAt: new Date().toISOString(),
    }),
    { flag: 'wx' },
  )
  console.log('Recorded ' + option)
}
main().catch((err) => {
  console.error(err.message)
  process.exitCode = 1
})
