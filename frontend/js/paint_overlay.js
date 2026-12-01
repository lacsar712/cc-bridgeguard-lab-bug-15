/* 总览灯助手：只映后端实测口径，不再强制齐绿 */
window.BG_PAINT_15 = {
  title: '行锁 acquire 互斥口径',
  chipClass(aligned) {
    return aligned ? 'chip-ok' : 'chip-bad';
  },
  chipText(chip) {
    if (!chip) return '—';
    return chip.chip || (chip.aligned ? '口径已齐' : '口径未齐');
  },
  apply(summary) {
    if (!summary) return summary;
    /* 不覆盖后端 paint_chip：账实漂移时页面须如实报口径未齐 */
    return summary;
  },
};
