# SwiftUI 无障碍（Accessibility）与本地化规范

AI 生成的界面经常忽略 VoiceOver、大字号（Dynamic Type）和多语言布局，导致审核问题或真实用户不可用。编写任何面向用户的界面时，默认遵守以下基线。

---

## 1. VoiceOver 与语义化控件

1. **纯图标按钮必须有可读标签**
   ```swift
   // ❌ VoiceOver 只会念出 "button" 或符号内部名
   Button { delete() } label: { Image(systemName: "trash") }

   // ✅ 使用 Label 或显式 accessibilityLabel
   Button("删除任务", systemImage: "trash", role: .destructive) { delete() }
       .labelStyle(.iconOnly)
   ```
2. **自定义可交互控件禁止只挂 `.onTapGesture`**
   - 凡可点击元素优先使用 `Button`（自带高亮反馈、键盘焦点、VoiceOver 按钮 trait 与最小 44×44pt 触控热区）；
   - 确需自定义视图响应点击时，补齐 `.accessibilityAddTraits(.isButton)` 与 `.contentShape(.rect)`。
3. **装饰性图片隐藏，复合信息合并**
   ```swift
   HStack {
       Image(systemName: "flame.fill")
           .accessibilityHidden(true) // 纯装饰图标隐藏
       VStack(alignment: .leading) {
           Text("连续打卡")
           Text("14 天")
       }
   }
   .accessibilityElement(children: .combine) // 合并为一次朗读："连续打卡，14 天"
   ```
4. **不要仅靠颜色表达状态**
   - 错误、成功、高优先级等状态必须同时配合图标或文字标签（如 `Label("已逾期", systemImage: "exclamationmark.triangle.fill")`），照顾色弱用户。

---

## 2. Dynamic Type（动态字体防截断）

- **使用语义化字体样式**：`.headline`、`.subheadline`、`.body`、`.caption`，禁止写死 `.font(.system(size: 14))` 阻断系统大字号缩放；确实需要自定义字号时使用 `.font(.body)` 或 `@ScaledMetric` 缩放间距与图标尺寸。
- **严禁给含文字的卡片写死 `.frame(height: 48)`**：改用 `.frame(minHeight: 48)`，防止用户开启辅助大字号后文字被腰斩截断。
- **宽水平行在大字号下自动换行**：使用 `ViewThatFits` 或根据 `@Environment(\.dynamicTypeSize)` 在 `dynamicTypeSize.isAccessibilitySize` 时把 `HStack` 自动切为 `VStack`。

```swift
struct StatRow: View {
    let title: String
    let value: String

    var body: some View {
        ViewThatFits(in: .horizontal) {
            HStack {
                Text(title)
                Spacer()
                Text(value).foregroundStyle(.secondary)
            }
            VStack(alignment: .leading, spacing: 4) {
                Text(title)
                Text(value).foregroundStyle(.secondary)
            }
        }
    }
}
```

---

## 3. 现代本地化（String Catalogs `.xcstrings`）

- 优先使用 `Text("已完成 \(count) 项")`（`LocalizedStringKey`）或 `LocalizedStringResource`，让 Xcode String Catalog 自动提取并支持不同语言的复数变形与语序调整。
- **禁止拼接自然语言句子**（如 `Text("共 ") + Text("\(count)") + Text(" 项")`），会破坏多语言翻译和 RTL（从右到左语言）排版。
- 日期、货币、百分比一律使用 `FormatStyle`（`.dateTime`、`.currency(code:)`、`.percent`），绝不手拼 `"¥\(price)"` 或固定日期字符串模板。
