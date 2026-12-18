# 地球纹理包｜离线使用

作者及来源：[Solar System Scope](https://www.solarsystemscope.com/textures/)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本仓库使用 [DrSeedon/space-sim 固定版本](https://github.com/DrSeedon/space-sim/tree/7cc4519413d1fb7f5649b3f8ddd65f0a0117347c/assets/textures) 中的 8k_earth_*.jpg，参见[镜像署名说明](https://github.com/DrSeedon/space-sim/blob/7cc4519413d1fb7f5649b3f8ddd65f0a0117347c/README.md#credits)。原站访问受限，许可信息依据镜像声明，未向原站核验原件。去掉文件名前缀，保留下载的 JPEG 字节。法线与反射图为镜像 JPEG 版本。未采用原始 NASA 数据，不能标成实测地形或实时卫星照片。

发布预览和成片时在说明中保留作者、原站、许可及实际改动。可复制以下署名并按实际使用增删。

> Earth textures by Solar System Scope (https://www.solarsystemscope.com/textures/), CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). JPEG copies via DrSeedon/space-sim. Adapted for 2earth with color grading, material mapping and simulated deformation.

四张均为 8192×4096 等距圆柱图。左西右东，北上南下，本初子午线居中。Blender 采用下边为 V=0。使用 Geography UV，不再翻转。日间图为合成颜色，有原生亮度变化，法线强度从小到大试。

|文件|读取方式|用途|
|---|---|---|
|[daymap.jpg](daymap.jpg)|sRGB|无云日间颜色，保持色彩管理，勿再做一次伽马校正|
|[specular.jpg](specular.jpg)|Non-Color，R 通道|水面权重，白水黑陆。水面镜面响应和粗糙度共用；非科学分类，包含湖泊，不能用于海拔或淹没计算|
|[normal.jpg](normal.jpg)|Non-Color，切线空间|仅供表面光照。保持几何轮廓。高程或几何位移不可由此读出|
|[clouds.jpg](clouds.jpg)|Non-Color，R 通道|T12 云覆盖示意，亮处云多。不是透明 PNG，不读 alpha|

## 验证

    python3 -B tools/check_earth.py
    blender -b --factory-startup --python-exit-code 1 -P tools/check_earth.py

第一条核对固定 SHA256，第二条还会逐张解码并测地标。下载时另外核对了 GitHub 固定提交中四个 blob 的 Git 哈希。颜色与水面图在太平洋 (−140°,0°)、撒哈拉 (15°,24°)、印度洋 (90°,−20°)、亚马孙 (−62°,−7°) 的水面通道分别为 255、0、255、0。对 JPEG 原始行 800–3299，以 B−R>35 粗估水域，与反射图 R>127 比较，像素不一致约 0.19%，平移 8 像素后约 1.65%–1.82%。这是对齐抽查，不代表真实海岸分类精度。云层无固定海岸对应关系。

8K 在赤道约每纹素 4.9 km。863 帧取景宽 0.40R 时，近画面中心切向每纹素约占 1.84 个预览像素；掠射角会改变投影。不要以无限放大贴图替代特写层次。
