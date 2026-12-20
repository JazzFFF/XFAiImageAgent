/**
 * 对齐清单 · M5
 * Mocks: 04-export.html / 04b-export-print.html
 * - 三步确认；预览非 4K；确认后入队
 * - 印刷 mm→300dpi 只读像素 + 说明.txt
 * - 历史路径丢失标红
 * - 禁止：只改 DPI 冒充
 */
export const M5_ALIGN = {
  mocks: [
    'all_docs/design/visual/方案2/mocks/04-export.html',
    'all_docs/design/visual/方案2/mocks/04b-export-print.html',
  ],
} as const
