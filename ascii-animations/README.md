# ASCII 动画合集

用 Python（pygame + numpy）把 3D 点云画成彩色字符的小动画。
原理：先用公式生成大量 3D 点，每帧投影到 88×74 的字符格里，点越密越亮就用越"实"的字符。

## 运行

需要 Python 3.9+：

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/python lantern_ascii.py
```

通用按键：`Space` 暂停 · `R` 从头开始 · `S` 截图 · `Esc` 退出。

无窗口截单帧（用来检查画面）：

```bash
./venv/bin/python lantern_ascii.py --shot 17 out.png
```

## 动画场景

| 文件 | 内容 | 时长 | 预览 |
|---|---|---|---|
| `lantern_ascii.py` | 灯笼：细绳垂下、金骨架逐根画出、红灯面像水一样充满、点亮、流苏垂落摆动、火星与远景烟花、福字被一股火星绕灯拼成 | 23 秒，无缝循环 | `previews/lantern.png` |
| `sky_lanterns.py` | 孔明灯：星空、山与湖面倒影，暖橙色孔明灯从右下角湖面一盏盏点亮升空，有一盏大灯由远飘近再远去 | 16 秒，无缝循环 | `previews/sky_lanterns.png` |
| `racket_ascii.py` | 球拍：红拍框白拍线随一颗上升的绿球同时长出，球到拍面中心即被打出，拍头转角度，不断有新球 | 持续循环打球 | `previews/racket.png` |
| `christmas_room.py` | 圣诞树：松枝裙摆一层层落下，先白热再冷却成绿；白色光点绕树一圈圈画出金色灯带；彩球沿灯带弹出，树顶星星亮起，三份小礼物落下。房间只留壁炉，树和火互相映出暖光；两层飘雪。字符格更细（120×92） | 14 秒，无缝循环 | `previews/christmas_room.png` |
| `sunset_bridge.py` | 落日过桥：先搭起地景、桥面和钢拱，再从太阳附近向外铺开晚霞。车流穿过逐盏点亮的桥灯，远城和高空闪起点点微光 | 约 22 秒进入暮色，水波、星光和车流继续运动 | [动图](#落日过桥预览) · [MP4](previews/sunset-crossing.mp4) |
| `sunset_bridge_sparse.py` | 落日过桥字符版：大号彩色字符填出车身、建筑和桥面，醒目的括号勾勒边缘 | 随场景搭建，湖面星芒持续闪动 | [动图](#落日过桥稀疏版) · [MP4](previews/sunset-crossing-sparse.mp4) |

## 落日过桥预览

桥面约在第 3 秒开始铺设，第 7 秒开始架拱，第 11 秒左右出现太阳。预览最后保留了几秒暮色。

场景使用 240 × 196 的字符网格。天空的底色从橙金过渡到玫紫和靛蓝，云层保留细小字符纹理。全分辨率 MP4 可以看清车窗、车灯和远处楼群的窗格。

太阳边缘融入晚霞。白色桥拱和两侧护栏带有掠过的亮光，远城用细白线勾勒，黑色树林旁的河面偶尔闪出错开的白色字符。

![落日过桥的彩色 ASCII 动画，车流双向穿过钢拱桥，晚霞映在河面上](previews/sunset-crossing.gif)

[查看高清静帧](previews/sunset-crossing-detail.png) · [查看 MP4 文件](previews/sunset-crossing.mp4)。在 GitHub 文件页点击 **Download raw file** 即可下载视频。

## 落日过桥稀疏版

默认使用 80 × 69 的网格和 22 像素的等宽字体。背景纯黑，晚霞、桥灯和水面的颜色都由字符呈现。桥面、车身和楼体的内部更密实，边缘仍按方向使用括号。亮度越高，字符笔画越密。桥和晚霞在原位换字，只有水面的星芒错开闪烁。

![落日过桥稀疏版，字符持续轮换，湖面闪出短星芒](previews/sunset-crossing-sparse.gif)

[查看新版对比图](previews/sunset-crossing-character-comparison.png) · [查看高清静帧](previews/sunset-crossing-sparse-detail.png) · [查看 MP4 文件](previews/sunset-crossing-sparse.mp4)

从本目录运行 `./venv/bin/python sunset_bridge_sparse.py --help` 可查看独立的渲染选项。

| 参数 | 默认值 | 调整内容 |
|---|---|---|
| `--font-size` | `22` | 字号（像素） |
| `--cell-width` | `15` | 字符格的横向间距（像素） |
| `--cell-height` | `23` | 字符格的纵向间距（像素） |
| `--glyph-pools` | `tx ae$ 0&#Q B8Q#` | 按亮度从低到高排列的四组字符 |
| `--surface-density` | `0.86` | 物体内部和环境纹理的覆盖率（0–1） |
| `--background-opacity` | `0` | 环境底色的比例（0–1） |
| `--glow-intensity` | `0.13` | 字符柔光的强度（0–1） |

```bash
./venv/bin/python sunset_bridge_sparse.py --shot 17 sunset.png \
  --font-size 22 --cell-width 15 --cell-height 23 \
  --glyph-pools tx 'ae$' '0&#Q' 'B8Q#' \
  --surface-density 0.86 --background-opacity 0 --glow-intensity 0.13
```

## 动画 + 代码同屏（录视频用）

上面画面、下面代码一行行敲出来，和原视频一样：

```bash
./venv/bin/python showcase.py christmas_room
```

也可以将场景名换成 `lantern_ascii`、`sky_lanterns`、`racket_ascii`、`sunset_bridge` 或 `sunset_bridge_sparse`。打字速度是文件顶部的 `CPS`，代码区高度是 `PANEL_H`。
录屏：Mac 按 `Cmd+Shift+5`，框住窗口录制。

## 想改的话，从这里下手

- **灯笼**：颜色在文件顶部（`RED`、`GOLD`）；时间线写在文件开头的注释里；福字大小是 `build()` 里的 `size = 1.15`。
- **孔明灯**：灯的数量 `N_LANT`、循环时长 `LOOP`、大灯参数在 `HERO` 相关的几行。
- **圣诞房间**：裙摆时间 `T_TIER0, T_TIER_STEP, T_DROP`；灯带 `TG0, TGD`、圈数在 `garland_pos()` 的 `3.6`；彩球颜色在 `build_scene()` 的 `cols`；礼物 `boxes`；壁炉火焰数量 `FLAME_N`；字符格 `CW, CH, COLS, ROWS`。
- **球拍**：击球间隔 `PERIOD`、击球点 `P0`、拍面转角 `KEYS`、球拍大小 `SCALE`。

## archive/

`christmas_room_v1.py` 是第一版圣诞房间（蜡烛、藤编树裙、密灯），后来按“裙摆落下+灯带”的思路重做。

`tennis_serve.py` 是网球发球的第一版（像素人素材转字符），后来改成了不出现人的球拍版，这一版留作存档。
你实际运行时的截图保存在 `previews/tennis_serve_screenshot.png`。
素材在 `archive/assets/`（`sprite_sheet_48.png` 为发球动作精灵图）。运行方式：

```bash
./venv/bin/python archive/tennis_serve.py
```
