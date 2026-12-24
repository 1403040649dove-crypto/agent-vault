# 项目、简报与回执

每个独立项目用新版本目录。保留历轮 brief.json、两人的独立回执、主设回应和打样记录。一个版本只对应一套设计。以清晰的设计内容为准，哈希只用于识别变更，不能证明是谁作出的决定。

## 写设计简报

用 UTF-8 保存 brief.json。size_mm 是模型最长边，height_mm 为高，depth_mm 为厚，尺寸基于数字外形，充棉后需复测。opening_mm 为主返口长度。装饰、材料、毛向、绣位、部件清单、实际用途、单价或工艺约束放到相应字段。附参考资料时记录文件名和 SHA256，改图要更换版本与摘要。以下是结构示例，具体参数重新核准。

```json
{
  "id":"example","revision":"r1","title":"示例圆垫","units":"mm",
  "purpose":"验证掌心小圆垫的握感",
  "size_mm":120,"height_mm":120,"depth_mm":24,
  "form":"前后两片，按四等分点对齐，底部留返口",
  "material":"短绒，毛向自上而下",
  "fabric":{"id":"demo","name":"Short pile","category":"pile","nap":true,"defaultAllowanceMm":6,"rollWidthMm":1500},
  "opening_mm":45,
  "assembly":"正面相对，沿净缝线车缝，翻面后填棉并封口",
  "test":"核对四个定位点、回弹和手握感"
}
```

## 保留独立审查

- 阶段 design 运行 hash，两个不同的子智能体各自核对 brief.json 的字节摘要。设计审查员写回内容由主设计存为 design.design.json，开版师为 design.pattern.json。
- 阶段 proof 运行 proof 命令，将返回的同一个整体摘要和校样目录发给两人。校样需实际打开核验。分别保存为 proof.design.json 与 proof.pattern.json。任何改稿后重新核对，禁止沿用不匹配的摘要。
- 每份回执为同格式的 JSON 对象。reviewer 用实际独立任务名，role 只能取 design 或 pattern，stage 取 design 或 proof，revision 必须是本轮 brief.revision，sha256 为完整小写摘要。verdict 取 pass、revise 或 hold，blockers 为具体阻塞事项数组，reason 是依据，test 是复核动作。不得复制示例、编造审查或用空白意见放行。
- 补录讨论到项目内 review.md，记录谁反对什么、主设的处理、复审变化和未决项。任何阻塞项都要解决。未拿到证据时保持待审。确认授权后才能将记录另行分享。
