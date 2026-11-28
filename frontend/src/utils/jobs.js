export const RECRUIT_TYPES = [
  { value: 'intern', label: '实习' },
  { value: 'campus', label: '校招' },
  { value: 'social', label: '社招' },
]

export function recruitTypeLabel(value) {
  return RECRUIT_TYPES.find(item => item.value === value)?.label || '未提供'
}

export function originalJobUrl(value) {
  if (typeof value !== 'string') return ''
  const source = value.trim()
  try {
    const url = new URL(source)
    return ['http:', 'https:'].includes(url.protocol) ? source : ''
  } catch {
    return ''
  }
}
