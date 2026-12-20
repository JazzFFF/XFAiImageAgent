/**
 * 对齐清单 · T-STUDIO-01（M2）
 * Mocks: 01-studio.html / 01b-studio-empty.html / 01c-studio-loading.html
 * - 分区：顶栏壳 + 画布优先 + 底栏对话 + 右轨规格
 * - 态：空画布 / 生成中 / 有图（真产物 URL）
 * - 禁止：样张图冒充生成
 */
export const M2_ALIGN = {
  mocks: [
    'all_docs/design/visual/方案2/mocks/01-studio.html',
    'all_docs/design/visual/方案2/mocks/01b-studio-empty.html',
    'all_docs/design/visual/方案2/mocks/01c-studio-loading.html',
  ],
} as const
