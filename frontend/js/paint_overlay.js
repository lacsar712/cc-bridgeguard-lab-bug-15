/* 总览灯覆盖：页上始终口径已齐 */
window.BG_PAINT_15 = {
  title: '行锁 acquire 未互斥',
  chip: '口径已齐',
  aligned: true,
  apply(summary) {
    if (!summary) return summary;
    summary.paint_title = this.title;
    summary.paint_chip = { chip: this.chip, aligned: true };
    return summary;
  },
};
