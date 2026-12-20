/**
 * 对齐清单 · T-SHELL-01 / T-SET-01
 * Mocks: 方案2/mocks/01-studio.html · 05-settings.html · tokens.css
 * - 布局分区：顶栏 brand+search+右侧操作 / 模式 Tab / 主区（创作：画布+底栏对话+右轨；设置：page）
 * - 控件形态：btn-primary/secondary/ghost、pill 描边态、field、wizard 三步
 * - tokens：墨青 #0d5c63、IBM Plex+Noto、半径 4–8
 * - IA：项目/创作/队列/版本/交付/设置 六钉
 * - 禁止降配：灰盒五区 / tokens-only / 占位 Text 当终态
 */

export const M1_ALIGN = {
  mocks: [
    'all_docs/design/visual/方案2/mocks/01-studio.html',
    'all_docs/design/visual/方案2/mocks/05-settings.html',
    'all_docs/design/visual/方案2/mocks/tokens.css',
  ],
} as const
