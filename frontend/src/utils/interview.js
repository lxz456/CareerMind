const difficultyLabels = { easy: '简单', medium: '中等', hard: '困难' }

export function practiceModeLabel(mode, initialDifficulty = 'medium') {
  const difficulty = difficultyLabels[initialDifficulty] || '中等'
  return mode === 'fixed'
    ? `固定练习 · ${difficulty}`
    : `自适应挑战 · ${difficulty}起步`
}
