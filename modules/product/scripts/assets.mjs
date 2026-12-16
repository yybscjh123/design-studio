#!/usr/bin/env node
import { mkdirSync, writeFileSync, existsSync, renameSync, mkdtempSync, rmSync } from 'node:fs'
import { join, resolve, dirname } from 'node:path'
import { browser, measure, checkLayers, picture } from './pixels.mjs'
import { generateWithAgy } from './agy.mjs'
import { interact, requestBody } from './gemini.mjs'

const usage =
  'assets.mjs agy NEW_DIR "description" | inspect IMAGE... | verify PNG | import NEW_DIR PNG | [preview|send] asset|cutout|edit|layers|scene|mask|svg NEW_DIR RATIO 1K|2K "description" [source.png] [style.jpg] [layout.png] | stack SOURCE LAYER... | diff BASE MASK RESULT'
const assert = (ok, msg = usage) => {
  if (!ok) throw Error(msg)
}
const print = (value) => console.log(JSON.stringify(value, null, 2))
function proof(rows, layers) {
  const tags = rows.map(
    (r) => '<img src="' + r.file + '" width="' + r.width + '" height="' + r.height + '" alt="">',
  )
  const stack = layers ? '<figure>' + tags.join('') + '</figure>' : ''
  return (
    '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Product UI Design · Alpha proof</title><style>body{margin:3vw;font:16px system-ui;color:#334}section{display:grid;grid-template-columns:repeat(3,1fr);gap:1vw}figure,div{margin:0;display:grid;overflow:hidden}img{grid-area:1/1;width:100%;height:auto}figure{max-width:540px}div{border:1px solid #ddd}div:nth-child(2){background:#18232a}div:nth-child(3){background:#e4b774}</style>' +
    stack +
    tags
      .map(
        (tag, i) =>
          '<p>' +
          rows[i].file +
          '</p><section><div>' +
          tag +
          '</div><div>' +
          tag +
          '</div><div>' +
          tag +
          '</div></section>',
      )
      .join('')
  )
}
function pack(out, files, meta, sources = []) {
  const dest = resolve(out)
  assert(!existsSync(dest), 'Choose a new directory. Existing assets are preserved.')
  const base = dirname(dest)
  mkdirSync(base, { recursive: true })
  const stage = mkdtempSync(join(base, '.banana-'))
  try {
    const layers = meta.mode === 'layers'
    let svg
    if (meta.mode === 'svg') {
      const raw = files.shift()
      if (raw.length > 24 * 1024 * 1024) throw Error('Oversized SVG')
      const src = raw.toString('utf8')
      if (!/<svg[\s>]/i.test(src) || !/<\/svg\s*>/i.test(src)) throw Error('Missing SVG document')
      // Text-only quarantine. Counts are hints, never a sanitizer or permission to embed.
      svg = {
        file: 'source.svg.txt',
        bytes: raw.length,
        textTags: (src.match(/<text[\s>]/gi) || []).length,
        imageTags: (src.match(/<image[\s/>]/gi) || []).length,
        review:
          'Untrusted source. Verify text, fonts and external dependencies in isolation. Never inline as received.',
      }
      writeFileSync(join(stage, svg.file), raw, { flag: 'wx' })
    }
    const paths = files.map((buf, i) => {
      const file = join(
        stage,
        layers
          ? 'layer-' + i + '.png'
          : svg
            ? buf[0] === 255
              ? 'preview.jpg'
              : 'preview.png'
            : 'asset.png',
      )
      writeFileSync(file, buf, { flag: 'wx' })
      return file
    })
    const { images } = measure(paths)
    if (!['scene', 'mask', 'svg'].includes(meta.mode)) checkLayers(images, layers)
    else if (!svg && images[0].type !== 'png') throw Error('Expected PNG output')
    let comparison
    if (layers || meta.mode === 'mask') {
      try {
        comparison = measure([...sources, ...paths], layers ? 'stack' : 'diff')
      } catch (error) {
        comparison = { error: error.message, review: 'Cannot compare. Hold for review.' }
      }
    }
    const manifest = {
      ...meta,
      ...(svg ? { svg } : {}),
      ...(comparison ? { comparison } : {}),
      images,
      totalBytes: images.reduce((n, x) => n + x.bytes, svg?.bytes || 0),
      warnings: [
        ...(comparison?.error ? [comparison.error] : []),
        ...(comparison?.changed
          ? [layers ? 'Composite differs from source' : 'Protected pixels changed']
          : []),
        ...(comparison?.resized ? ['Output resolution differs from source'] : []),
        ...(meta.mode === 'mask' && comparison?.changedInside === 0
          ? ['Masked region unchanged']
          : []),
        ...(svg && !svg.textTags ? ['No apparent live text'] : []),
        ...images
          .filter(
            (r, i) =>
              r.touchesEdge && (!layers || i) && !['scene', 'svg', 'mask'].includes(meta.mode),
          )
          .map((r) => 'Inspect edge crop: ' + r.file),
      ],
    }
    writeFileSync(join(stage, 'manifest.json'), JSON.stringify(manifest, null, 2))
    writeFileSync(join(stage, 'proof.html'), proof(images, layers))
    renameSync(stage, dest)
    print({ dest, ...manifest })
  } finally {
    rmSync(stage, { recursive: true, force: true })
  }
}
async function main([action, mode, out, ratio, size, description, ...paths]) {
  if (action === 'stack' || action === 'diff') {
    const paths = process.argv.slice(3)
    assert(action === 'stack' ? paths.length >= 4 && paths.length <= 7 : paths.length === 3)
    if (action === 'stack') checkLayers(measure(paths.slice(1)).images, true)
    else assert(picture(paths[1]).type === 'png', 'Use a PNG mask')
    return print(measure(paths, action))
  }
  if (action === 'inspect' || action === 'verify') {
    const inputs = process.argv.slice(3)
    assert(inputs.length > 0 && inputs.length <= 6)
    const result = measure(inputs)
    if (action === 'verify') checkLayers(result.images)
    return print(result)
  }
  if (action === 'agy') {
    assert(mode && out?.trim() && !ratio)
    assert(!existsSync(resolve(mode)), 'Choose an unused output directory')
    browser()
    const src = generateWithAgy(out, true)
    const ref = picture(src)
    try {
      return pack(mode, [Buffer.from(ref.src.split(',')[1], 'base64')], {
        mode: 'asset',
        provider: 'Antigravity CLI',
        model: 'unverified',
      })
    } catch (error) {
      throw Error(error.message + ' Original preserved at ' + src)
    }
  }
  if (action === 'import') {
    assert(mode && out && !ratio)
    const ref = picture(out)
    return pack(mode, [Buffer.from(ref.src.split(',')[1], 'base64')], {
      mode: 'import',
      provider: 'external-unverified',
    })
  }
  assert(
    ['preview', 'send'].includes(action) &&
      ['asset', 'cutout', 'edit', 'layers', 'scene', 'mask', 'svg'].includes(mode),
  )
  assert(
    (mode === 'mask'
      ? ratio === 'auto'
      : [
          '1:1',
          '16:9',
          '9:16',
          '3:4',
          '4:3',
          '2:3',
          '3:2',
          '4:5',
          '5:4',
          '21:9',
          '4:1',
          '1:4',
          '8:1',
          '1:8',
        ].includes(ratio)) &&
      ['1K', '2K'].includes(size) &&
      description?.trim(),
  )
  assert(
    {
      asset: [0, 1, 2],
      cutout: [1, 2],
      edit: [1, 2],
      layers: [1],
      mask: [2],
      scene: [1, 2, 3],
      svg: [0, 1],
    }[mode].includes(paths.length),
  )
  assert(!existsSync(resolve(out)), 'Choose an unused output directory')
  const refs = paths.map(picture)
  assert(
    refs.reduce((n, r) => n + r.bytes, 0) <= 14 * 1024 * 1024,
    'Reduce reference payload before upload',
  )
  if (mode === 'mask') {
    assert(refs[1].type === 'png', 'Use a PNG mask')
    assert(ratio === 'auto' && size === '2K', 'Use auto 2K to preserve the base frame')
    measure(paths, 'mask')
  }
  if (mode === 'edit') checkLayers(measure([paths[0]]).images)
  if (mode === 'layers') {
    const [img] = measure(paths).images
    const [w, h] = ratio.split(':').map(Number)
    assert(
      Math.abs(img.width / img.height / (w / h) - 1) < 0.035,
      'Match source aspect ratio for layers',
    )
  }
  const input = { description, size, refs: refs.map((r) => r.src) }
  const body = requestBody(mode, input, ratio)
  if (action === 'preview') {
    for (const part of body.input)
      if (part.type === 'image') part.data = '[local reference omitted]'
    return print({ paths, requests: 1, body })
  }
  browser() // avoid billing a request if verification cannot run
  const images = await interact(
    process.env.GEMINI_API_KEY || '',
    mode,
    input,
    ratio,
    AbortSignal.timeout(360000),
  )
  pack(
    out,
    images.map((src) => Buffer.from(src.split(',')[1], 'base64')),
    { mode, model: body.model, ratio, size, references: refs.map((r) => r.sha256) },
    paths,
  )
}
main(process.argv.slice(2)).catch((error) => {
  console.error(error.message)
  process.exitCode = 1
})
