# T14 A阶段48秒样片

状态：自测完成，代码与样片提交供正式独立验收；当前尚未标待审。基线为已推送的T13 `660738cb0043b1477fc5eb155ab6a7ca8c9aee8d`。不进入T15。

## 实现与输入

复用已通过T13的文字合成及PNG旁车验证，新增 `python3 -m delivery.preview --stage A`，与显式 `--start/--end` 互斥。范围来自index的S1–S4连续区间，不从总行数或固定48秒猜测；B索引已含后续帧时仍只截取A。纯A索引额外校验结束位置等于总行数，拒绝未归属尾帧。支持变更fps/镜头时长，所有原PNG保持无字。

T14只改delivery/preview.py和专项测试，不修改render源文件、相机、轨道、时钟或验收器，所以T12/T13当前原图recipe继续有效。当前配置仍960×540、24fps、48秒、1152帧；Cycles CPU、8样本、无降噪。中文图层字体、前向速率及原速容差沿用T13正式独立验收结果。

独立预审模型gpt-6.3-astra high未发现阻塞；建议补强纯A尾帧约束，已在白名单内实现并补失败测试。首轮专项4/4（2.761s）、公共51/51（236.590s）通过；增强后的最终测试结果以当前special.log/regression.log为准，旧日志*-before-strict-A.log仅为历史。

## 快照、缓存及可恢复渲染

快照 `/tmp/2earth-T14-audit/state.json` 在任何本卡改动前建立。启动预检、A重新导出、1152帧审计通过。扫描1152张现有原件后，109张当前有效、1043张需要渲染，计划22批，每批最多48；每批前复查render源码/素材/config配方、frames与index摘要，结束逐张验证PNG/行/recipe/倍率，非零退出立即停止。控制器 `build/T14/render_batches.py` 用独占PID锁防重复运行，run-000及后续恢复run均保留独立计划和批日志，复跑只选失效/缺失帧，不覆写历史日志。

初始计划 render-plan-initial.json；当前进度 render-state.json；进程日志 render-controller.log；逐批证据 run-000/batch-*.log。中断恢复先检查原PID/lock和state，原进程仍在就继续等，不启动重复任务。原进程已退出时核对同一快照、配置、源码和缓存后重跑控制器，生成新run，保留旧证据。

有效原件在cache-at-start/留存。公共回归会写旧baseline机位的0/1151，因此最终回归后恢复两对PNG+JSON并验证，记录restored-cache.log。T13原缓存清单与末96帧文字层分别保存T13-cache-manifest.json、T13-overlay/；tail_check.py逐帧比较当前原图/行/配方/倍率及文字层，编码前tail-before、编码后tail-after都要通过；允许H.264全段与短段有损编码差异。

渲染前剩余59.27GiB；按各镜代表帧估1043张约2–5小时，新增原图和全量解码约数GiB。首批48张实际420.386s（均值8.758s），第二批示意远景约2.4s/帧；后段特写预计17–22s/帧。完整成本见最终记录；不降采样或扩大范围。原0/1151恢复与公开测试占用另记，未冒充正式成片。

## 命令

```
python3 -B tools/guard.py begin T14 /tmp/2earth-T14-audit/state.json
python3 tools/preflight.py
python3 -m edit.export --stage A
python3 -B tools/audit_frames.py A
python3 -B -m unittest discover -s tests -p test_t14.py -v
python3 -B tools/check.py
python3 -B -m unittest discover -s tests -v
python3 build/T14/render_batches.py
python3 build/T14/tail_check.py
python3 -m delivery.preview --stage A
python3 build/T14/tail_check.py --after
python3 -B tools/verify_preview.py T14
```

## 计划保留的审查材料

交付approach.mp4、contact_sheet.jpg六帧（47、107、503、767、863、1151）；全部1152帧绝对编号解码留build/T14/decoded/，切点证据覆盖47→48、143→144、287→288、431→432、575→576、671→672、767→768、862→863及156→157，并完整检查末12秒864…1151。

检查倒计时逐帧不回跳、767=01:00、863=00:10/慢放、1150=00:01、1151清屏。旋向、轮廓、时间标识、接触接缝各记录具体帧号；判断越肩前景是否过窄、862→863是否像分离、最后12秒节奏。只记录对责任卡/机位的建议，不在T14私改上游。

实际抽帧观察与原速播放器观看分开记录；云桌面已确认可访问本地视频且提供ffplay，已实际播放48秒样片，详情见最终记录。最终自测及证据冻结后交独立验收，通过后才记待审，供用户方向审核。

纯A尾帧补强后的最终专项4/4（0.649s）、完整公共51/51（182.239s）、数值8距离与A1152审计均通过。0/1151两对PNG+JSON已从cache-at-start恢复并重新核验；restored-cache.log记录当前recipe。tail-before已验证末96张源图与文字层与正式通过的T13逐字节一致。源码摘要source-manifest-frozen.json；之后不再修改生产代码。

自动后处理finish.py在控制器完整验证后才启动，生成full视频、1152解码、9切点组及末12秒证据，失败写finish.log并停止；不自动更新为待审或通过。实际观片与最终guard仍需执行者完成。

## 最终自测结果

[48秒接近样片](approach.mp4) · [六帧拼图](contact_sheet.jpg)

专项4/4（0.649s）、公共51/51（182.239s）、数值8距离及A1152审计通过。verify_preview T14确认1152帧、恒定24fps、48.000秒、960×540、H.264、首帧PTS为0，FFmpeg -xerror全量解码通过；无音轨。build与reviews视频副本逐字节一致。末96帧的源PNG/行/配方/倍率与文字层，在编码前后都和T13逐帧一致，允许成片H.264压缩差异。

1043张新增原帧按22批完成并逐张验真，建场+渲染合计 8116.377s（2.255小时，均值7.782s/帧），另复用109张。最终1152张原件全部复验通过；成本逐批记录于report.json与run-000日志。视频 21,170,635 字节，SHA-256 `d0055cedb845f109fa6093dc28ab8c4aa4b5e9cc65484dbdc37a7a81f7b3f0d7`。剩余磁盘57.96GiB。

完整解码为build/T14/decoded/000000.png…001151.png。已实际打开六帧拼图、9组切点前后图（47→48、143→144、156→157、287→288、431→432、575→576、671→672、767→768、862→863），以及末12秒864…1151的全部24组十二帧拼图，另以原尺寸查看767、863、1150、1151。

实际播放：通过cloud-desktop在本地ffplay按1×播放完整48秒，观察到播放窗口显示近景、快进双球与慢放间隙，播放器自然退出，exit=0。日志playback-full.log到47.93s，显示设备运行时报告11帧丢帧；播放不替代已经完成的1152/1152文件解码及绝对帧检查。没有声称播放设备逐帧无丢帧。

|评审项|观察与帧号|
|---|---|
|旋向|155…159地标按同一方向连续推进，156→157从超速标志切为普通材质，保留轮廓，色彩对比略增；0…47超高速段不能凭低采样判断旋向。末段物理自转极小，仍采用数据与既有UV验证，未冒称肉眼辨清所有旋向。|
|轮廓|47→48与143→144为示意机位进出；287→288远景、431→432越肩、575→576回正均能辨认主体。671→672、767→768轮廓连续。越肩前景仍很窄。|
|时间标识|384帧倒计时逐帧检查不回跳；767=01:00/快进、863=00:10/慢放、1150=00:01/慢放、1151无字。章节淡入起点透明，示意标识只在48…143持续存在，未见缺字/裁切。|
|接触接缝|864…1151未见气雾桥接、爆闪或轮廓穿插，1151按原几何接触并清屏；暗侧接缝仍黑，地表接触的可读性偏弱，保留T12噪点和阴影风险。|

三项方向建议：503及432…575越肩前景过窄，建议用户判断是否增加前景弧线；862→863放大后缝隙屏幕宽度增加，有突然分离的观感，建议后续由T10B责任卡做匹配取景或转场；864…1151最后12秒变化很细，节奏偏缓，建议用户判断保留慢放还是调整节奏。当前不修改相机/时钟或上游材料，技术自测与这些方向选择分别记录。

证据索引：special.log、regression.log、check.log、audit-final.log、verify.log、ffprobe.json、final-validation.log、cache-manifest.json、tail-before/after.json与.log、countdown.json、source-manifest-frozen.json、cuts/、last12/、playback-full.log/.status。预期mock编码失败会在公共日志尾部打印FAIL，最终51项测试均为OK。中断期间原后台继续完成，恢复后没有重复渲染、降标准或越过T15。

正式独立验收模型及结论待reviewer返回后补充；通过后才将T14标待审，集中交用户方向审核。
