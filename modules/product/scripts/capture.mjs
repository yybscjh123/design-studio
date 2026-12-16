#!/usr/bin/env node
// Render a trusted, self-contained local draft in a disposable Chromium profile.
import { mkdtempSync, writeFileSync, existsSync, rmSync, copyFileSync, constants } from 'node:fs'
import { join, resolve } from 'node:path'
import { tmpdir } from 'node:os'
import { pathToFileURL } from 'node:url'
import { spawnSync } from 'node:child_process'
const [file, out, w = '1440', h = '900'] = process.argv.slice(2)
if (
  !file ||
  !out ||
  !existsSync(file) ||
  !file.endsWith('.html') ||
  !out.endsWith('.png') ||
  ![w, h].every((n) => Number.isInteger(+n) && +n >= 300 && +n <= 4096)
)
  throw Error('capture.mjs input.html output.png width height')
import { browser as findBrowser } from './pixels.mjs'
const browser = findBrowser()
const dir = mkdtempSync(join(tmpdir(), 'banana2ui-shot-'))
try {
  const dest = join(dir, 'draft.png')
  // Some desktop Chrome builds clamp the layout viewport to 500px before cropping.
  const wrapper = join(dir, 'viewport.html')
  const href = pathToFileURL(resolve(file)).href.replaceAll('&', '&amp;').replaceAll('"', '&quot;')
  writeFileSync(
    wrapper,
    '<!doctype html><style>*{border:0;margin:0}iframe{display:block}</style><iframe width="' +
      w +
      '" height="' +
      h +
      '" src="' +
      href +
      '"></iframe>',
  )
  const r = spawnSync(
    browser,
    [
      '--headless',
      '--disable-extensions',
      '--disable-background-networking',
      '--no-first-run',
      '--no-default-browser-check',
      '--hide-scrollbars',
      '--force-device-scale-factor=1',
      '--user-data-dir=' + dir,
      '--window-size=' + w + ',' + h,
      '--virtual-time-budget=3500',
      '--screenshot=' + dest,
      pathToFileURL(wrapper).href,
    ],
    { timeout: 90000, encoding: 'utf8' },
  )
  if (r.status !== 0 || !existsSync(dest))
    throw Error('Chromium did not capture this draft. Check the file and browser.')
  copyFileSync(dest, out, constants.COPYFILE_EXCL)
  console.log(out)
} finally {
  rmSync(dir, { recursive: true, force: true, maxRetries: 3 })
}
