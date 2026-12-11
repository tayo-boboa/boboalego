const SLIDE_EMOJI: Record<string, string> = {
  title: '🏕️',
  objective: '🎯',
  activity: '🛠️',
  challenge: '🚀',
  discussion: '💬',
  reflection: '🧠',
  cleanup: '🧹',
  legal: '📄',
}

export function slideEmoji(kind: string): string {
  return SLIDE_EMOJI[kind] ?? '🍃'
}
