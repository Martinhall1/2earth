# 2earth｜如果两颗地球正面相撞

第一阶段交付。先读 [物理研究](docs/physics.md)，或从 [任务索引](TASKS.md) 派工。执行规则见 [AGENTS.md](AGENTS.md)，状态见 [进度表](PROGRESS.md)。当前包含研究计算与任务检查工具，视频工程从 T01 开始。

在仓库根目录运行，Python 3 标准库即可。

    python3 -B tools/check.py
    python3 tools/timeline.py | diff -u docs/timeline.csv -

第一条用数值积分、能量和速度导数核对解析解。第二条复核 [九个距离节点](docs/timeline.csv)，无差异即通过。CSV 的空白代表超出采用范围。

地表纹理来源、许可及离线校验见 [素材说明](assets/earth/README.md)。
