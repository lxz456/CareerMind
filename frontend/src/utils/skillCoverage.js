const key = (value) =>
  String(value || '')
    .normalize('NFKC')
    .replace(/\s+/g, '')
    .toLowerCase()
const level = (value, required = false) => {
  if (
    value == null ||
    value === '' ||
    typeof value === 'boolean' ||
    !Number.isFinite(Number(value))
  )
    return null
  const result = Math.max(0, Math.min(5, Math.round(Number(value))))
  return required && result === 0 ? null : result
}

export function skillCoverage(data = {}) {
  let source = data.skill_assessments
  if (!Array.isArray(source)) {
    const current = new Map(
      (data.current_skills || []).map((row) => [key(row.skill), row]),
    )
    const gaps = new Map((data.gaps || []).map((row) => [key(row.skill), row]))
    const required = new Map()
    for (const row of data.required_skills || []) {
      if (!row.skill) continue
      const previous = required.get(key(row.skill))
      if (
        !previous ||
        (level(row.level, true) || 0) > (level(previous.level, true) || 0)
      )
        required.set(key(row.skill), row)
    }
    source = [...required.values()].map((row) => {
      const assessed = current.get(key(row.skill)) || {},
        gap = gaps.get(key(row.skill)) || {}
      let value = null
      for (const [entry, field] of [
        [assessed, 'level'],
        [gap, 'current_level'],
      ]) {
        const candidate = level(entry[field])
        if (
          candidate !== null &&
          (candidate > 0 || entry.assessment_status === 'assessed')
        ) {
          value = candidate
          break
        }
      }
      return {
        skill: row.skill,
        current_level: value,
        required_level: row.level,
        priority: gap.priority || row.priority || 'medium',
      }
    })
  }
  const rows = source.map((row) => {
    const current = level(row.current_level),
      required = level(row.required_level, true)
    const status =
      current === null || required === null
        ? 'unconfirmed'
        : current >= required
          ? 'covered'
          : 'partial'
    return {
      ...row,
      current_level: current,
      required_level: required,
      status,
      coverage:
        required === null ? 0 : Math.min((current || 0) / required, 1) * 100,
    }
  })
  const summary = { total: rows.length, covered: 0, partial: 0, unconfirmed: 0 }
  rows.forEach((row) => summary[row.status]++)
  const percentage =
    rows.length && rows.every((row) => row.required_level !== null)
      ? Math.round(
          (rows.reduce(
            (sum, row) =>
              sum +
              Math.min(row.current_level || 0, row.required_level) *
                (60 / row.required_level),
            0,
          ) *
            100) /
            (rows.length * 60),
        )
      : null
  return { rows, summary, percentage }
}
