# T14B 低成本试拍

模型：当前执行环境实际模型（无法切换外部模型）。

复现：`python3 -m render.story_preview && python3 -m delivery.story_preview`。
输出为 640×360、12 fps、144 帧、12 秒无声 H.264；每段 24 个不同源帧，映射保存在 `build/story/preview.jsonl`。

代表帧：`contact_sheet.jpg`；接触/形变示意：`shape.jpg`。本试拍为低成本时序与构图验证，地表与相机仍属示意，未宣称完成正式 T14。
