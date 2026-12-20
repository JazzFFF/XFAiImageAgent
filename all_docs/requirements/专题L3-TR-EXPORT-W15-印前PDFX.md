# 专题 L3：印前真功能 W1.5（TR-EXPORT-W15）

> 日期：2026-08-31 | 分期：**W1.5 必有**（自 Wave1 M5 印刷最小包升级）  
> 对标：CAP-EXP-05 出血/裁切 · CAP-EXP-06 CMYK/PDF-X  
> 关联：`专题L3-TR-EXPORT-双出口.md` · DEF-W15-PRINT  
> **阻塞批准：否**（Wave1 已批准；本专题为 W1.5 加深）  
> **定位：** 在 M5 真像素重采样基础上，产出 **可送印厂** 的 CMYK + 出血 + PDF/X-1a 包；**不是**仅改说明文案，**不是** RGB 假 CMYK 通道填充。

---

## 1. 四分术语

| 术语 | 含义 |
|------|------|
| **本能力** | 用户确认印刷导出 → Job → 磁盘产出 CMYK TIFF + PDF/X-1a + 更新说明 |
| **易混 A · M5 最小包** | 仅 sRGB PNG +「请转 CMYK」文字 — **W1 已完成，W1.5 升级** |
| **易混 B · 假 CMYK** | RGB 四通道复制或只改 PDF 元数据 — **禁止** |
| **易混 C · 印厂全工艺** | 专色、装订、陷印算法、ICC 自定义链 — **W2+** |

---

## 2. L2

| ID | L2 | 分期 |
|----|-----|------|
| CAP-EXP-05 | 出血区（默认 3 mm）+ 裁切线 | **W1.5 必有** |
| CAP-EXP-06 | ICC CMYK（ISO Coated v2 / FOGRA39）+ PDF/X-1a | **W1.5 必有** |
| CAP-EXP-04 | 印刷说明（更新为真 CMYK/PDF 路径） | **W1.5 延续** |

---

## 3. 范围 / Spike

| 做 | 不做（W1.5） |
|----|-------------|
| sRGB→CMYK（ImageCms + ECI ISOcoated_v2） | 用户自选 ICC 链 |
| 出血 edge-replicate 扩展（可配 mm） | 智能内容感知出血 |
| PDF/X-1a：TrimBox/BleedBox/OutputIntent/GTS_PDFXVersion | PDF/X-4、透明 |
| CMYK TIFF 嵌入 ICC | 专色通道 |
| 裁切线（角 mark，mark 区外） | 套准色条、页码 |

### Spike

**无独立 Spike** — 依赖 Pillow ImageCms + pikepdf + reportlab；ICC 随仓 `app/export/icc/ISOcoated_v2_eci.icc`。

**钉死默认值：**

| 项 | 值 |
|----|-----|
| 出血 | 3 mm（可调 0–10） |
| ICC | ISO Coated v2 (ECI) / FOGRA39 |
| PDF | PDF/X-1a:2003 |
| DPI | 300（继承 M5） |
| 裁切线外距 | 3 mm（mark margin） |

---

## 4–6. REQ 摘要

| REQ | 验收 |
|-----|------|
| REQ-W15-BLEED | 全画布像素 = trim + 2×bleed；边缘为内容延伸非纯色块 |
| REQ-W15-CMYK | 输出 TIFF/PDF 为 CMYK 四通道；经 ICC 转换非 RGB 冒充 |
| REQ-W15-PDFX | PDF 含 OutputIntent(DestOutputProfile)、TrimBox、BleedBox、GTS_PDFXVersion |
| REQ-W15-README | 说明列出 trim/bleed 尺寸、ICC、PDF 路径 |
| REQ-W15-REAL | 禁止 stub；verify 脚本读 PDF 结构与像素模式 |

---

## 8. 边界

≠ M5 仅 PNG；≠ 印厂 RIP 全替；≠ 4K 屏显出口。

---

## 技术实现标准

- **PRODUCT：** `prepress.build_print_pack()` → `print.pdf` + `print_cmyk.tif` + `印刷说明.txt` + 可选 `print_trim.png`（预览）。
- **禁止：** 只改 README；RGB PDF 标 CMYK；无 OutputIntent 称 PDF/X。
- **契约：** 入 `print_spec` + `bleed_mm`；出 `ExportRecord.spec.prepress` 含 pdfx/cmyk/bleed 元数据。

---

## 验收 SC

| SC-ID | 场景 | 期望 | 证据 |
|-------|------|------|------|
| SC-W15-01 | A4 @300 + 3mm 出血 | full 像素 ≈ (2480+2×35)×(3508+2×35) | verify 脚本 |
| SC-W15-02 | CMYK TIFF | mode=CMYK；含 ICC | Pillow 读头 |
| SC-W15-03 | PDF/X-1a | GTS_PDFXVersion + OutputIntent + Trim/Bleed | pikepdf 解析 |
| SC-W15-04 | UI 预览 | 显示出血/CMYK/PDF 说明 | ExportPage |
| SC-W15-05 | 说明文件 | 非「请转 CMYK」占位 | 文件内容 |

### 零人工

| auto | SC | 禁令 |
|------|-----|------|
| auto.prepress.bleed_pixels | SC-W15-01 | 禁止只断言 Job success |
| auto.prepress.cmyk_mode | SC-W15-02 | |
| auto.prepress.pdfx_keys | SC-W15-03 | 禁止不打开 PDF |

---

## 挂接

Catalog D5 · `专题L3-TR-EXPORT-双出口` · SCR-04 · DEF-W15-PRINT · 本文件

## B2 决策（2026-08-31 · 用户口头 W1.5 真功能）

| 题 | 决策 |
|----|------|
| B2.1 出血默认 | **3 mm** |
| B2.2 ICC | **ISO Coated v2 ECI（FOGRA39）** |
| B2.3 PDF 档 | **PDF/X-1a:2003** |
| B2.4 保留 RGB 预览 | **是**（print_trim.png 仅 trim 区 sRGB 预览） |
| B2.5 零人工 | **verify_prepress_w15.py** 入 `verify:all` 候补 |
