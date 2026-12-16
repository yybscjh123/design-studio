// Evaluate this expression inside a trusted rendered page. It reads layout only.
;(() => {
  const root = document.documentElement
  const warnings = []
  const styles = new Map()
  const elements = document.body.querySelectorAll('*')
  const issues = (el, issue) => {
    if (warnings.length < 100) warnings.push({ tag: el.localName, id: el.id, issue })
  }
  const contrastChecks = { measured: 0, needsReview: 0 }
  const rgba = (value) => {
    const parts = value.match(/^rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?\)$/)
    return parts && [Number(parts[1]), Number(parts[2]), Number(parts[3]), Number(parts[4] ?? 1)]
  }
  const over = (fg, bg) => {
    const alpha = fg[3] + bg[3] * (1 - fg[3])
    return [
      ...fg
        .slice(0, 3)
        .map((v, i) => (alpha ? (v * fg[3] + bg[i] * bg[3] * (1 - fg[3])) / alpha : 0)),
      alpha,
    ]
  }
  const luminance = (c) =>
    c
      .map((v) => v / 255)
      .reduce(
        (n, v, i) =>
          n +
          [0.2126, 0.7152, 0.0722][i] * (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4),
        0,
      )
  function contrast(el, s) {
    const ink = rgba(s.color)
    let bg = [0, 0, 0, 0]
    for (let p = el; p; p = p.parentElement) {
      const t = p === el ? s : getComputedStyle(p)
      if (
        t.opacity !== '1' ||
        t.mixBlendMode !== 'normal' ||
        t.filter !== 'none' ||
        t.backdropFilter !== 'none'
      )
        return contrastChecks.needsReview++
      if (bg[3] === 1) continue
      const fill = rgba(t.backgroundColor)
      if (!fill || t.backgroundImage !== 'none') return contrastChecks.needsReview++
      bg = over(bg, fill)
    }
    if (!ink || bg[3] !== 1) return contrastChecks.needsReview++
    contrastChecks.measured++
    const a = luminance(over(ink, bg).slice(0, 3)),
      b = luminance(bg.slice(0, 3))
    const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)
    const size = parseFloat(s.fontSize)
    if (ratio < (size >= 24 || (size >= 18.67 && parseInt(s.fontWeight) >= 700) ? 3 : 4.5))
      issues(el, 'Check text contrast ' + ratio.toFixed(2))
  }
  for (const el of Array.from(elements).slice(0, 5000)) {
    const s = getComputedStyle(el),
      r = el.getBoundingClientRect()
    if (!r.width || !r.height || s.visibility === 'hidden' || s.opacity === '0') continue
    if (el.matches('img') && (!el.complete || !el.naturalWidth)) issues(el, 'Image unavailable')
    if (el.matches('img:not([alt])')) issues(el, 'Missing alt')
    if (el.matches('button,a[href],input,select,textarea,[role=button]')) {
      if (Math.min(r.width, r.height) < 44) issues(el, 'Review hit area and spacing')
      const x = r.left + r.width / 2,
        y = r.top + r.height / 2
      if (
        x >= 0 &&
        y >= 0 &&
        x < root.clientWidth &&
        y < root.clientHeight &&
        s.pointerEvents !== 'none'
      ) {
        const hit = document.elementFromPoint(x, y)
        if (
          hit &&
          !el.contains(hit) &&
          ![...(el.labels || [])].some((label) => label.contains(hit))
        )
          issues(el, 'Review covered control center')
      }
      if (
        !el.textContent.trim() &&
        !el.labels?.length &&
        !el.getAttribute('aria-label') &&
        !el.hasAttribute('aria-labelledby') &&
        !el.querySelector('img[alt]:not([alt=""])')
      )
        issues(el, 'Check accessible name')
    }
    if (Array.from(el.childNodes).some((n) => n.nodeType === 3 && n.textContent.trim())) {
      const key = [
        s.fontFamily.split(',')[0],
        s.fontSize,
        s.lineHeight,
        s.fontWeight,
        s.color,
      ].join(' / ')
      styles.set(key, (styles.get(key) || 0) + 1)
      if (
        el.scrollWidth > el.clientWidth + 2 &&
        el.clientWidth &&
        ['hidden', 'clip'].includes(s.overflowX)
      )
        issues(el, 'Inspect clipped text')
      contrast(el, s)
    }
  }
  return {
    width: root.clientWidth,
    overflow: Math.max(0, root.scrollWidth - root.clientWidth),
    styles: [...styles].sort((a, b) => b[1] - a[1]).slice(0, 12),
    warnings,
    contrast: contrastChecks,
    truncated: elements.length > 5000 || warnings.length >= 100,
  }
})()
