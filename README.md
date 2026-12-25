# GirdeniaProp

面向 ANBERNIC RG DDS 的《新超级马力欧兄弟 Wii》Android 适配项目。名字取自 Wii 版的螺旋桨蘑菇。原版双屏版为 **test59**（`0.5.0-dds59`），[Newer Wii 适配版](newer/) 为 **test22**（`1.1.1-dds22`）。

本项目基于 **WitherBlitz** 与贡献者的 [NSMB Wii Multiplayer Recompilation](https://github.com/WitherBlitz/NSMB-Wii-Multiplayer-Recompilation)，采用 [NSMB-Wii-Recompilation v0.5.0 源码快照](https://github.com/WitherBlitz/NSMB-Wii-Recompilation/tree/e5fce0f26a2229b8ed70357d2d503780235c0eba)。上游基于 patchzyy 与贡献者的 [WiiCompiled](https://github.com/patchzyy/Wiicompiled)。感谢上游完成重编译、运行时和 Android 移植。

## Girdenia Home 卡片

原版使用 `PropWii`，Newer Wii 使用 `NewerWii`。两套构建分别调用各自工具目录中的 `home_card.py`，请和打包脚本一起复制。

将环境变量 `GIRDENIA_CARDS` 设为本机素材根目录的绝对路径，也可以在用户目录的 `.girdenia/cards-root.txt` 中写入这条路径（UTF-8）。环境变量优先。每款游戏的目录结构为 `<根目录>/<代号>/girdenia/`，只读取 `card.json`、`icon.png`、`upper.png`、`scene.json` 和 `sound.wav`。请将素材留在源码树外。

构建会在签名前把这五个文件写入 APK 的 `assets/girdenia/`。未配置素材根目录时沿用普通构建。配置后若文件缺失、包名不匹配或超出桌面读取上限，打包会报错。固定三维标题采用 format 2 单帧场景，轨道设置 `billboard: true`，不设旋转支点。可用 `jar tf game.apk` 检查路径。

## Newer Wii

基于 [Newer Team](https://newerteam.com/wii/) 的 Newer Super Mario Bros. Wii 1.1.1 美版，沿用上游重编译工具链。独立包名和存档，可与原版共存。下屏使用深蓝斜纹背景，选档、人数、角色和准备完成页以红底金边标出当前选项。原版保留浅色主题，两版共用选档页底部的立体操作按钮。三栏选档支持左右切换和直接触摸，大地图按当前角色显示模型、头像和路线。路易吉及两位奇诺比奥使用各自的多人进关语音。详见 [移植源码和验证记录](newer/README.md)。

## 原版双屏体验

上屏以 1200 × 720（5:3）显示游戏，下屏以 960 × 720 显示选项、路线和道具。界面面向单机游玩，隐藏了重编译版新增的设置和联机入口。

| 场景 | 上屏 | 下屏 |
|---|---|---|
| 标题与自动演示 | 标题、开场影片或关卡回放 | 缓慢滚动的浅蓝斜纹和中文操作提示。触摸或按 ＋ 开始，演示中可返回标题 |
| 选档与角色选择 | 存档信息和角色预览 | 点选存档、人数与角色。角色页也支持方向键跨行选择 |
| 大地图 | 当前关卡、星星币和命数 | 路线、世界选择和带按键提示的快捷菜单 |
| 关卡 | 常驻 HUD 只保留金币和时间 | 跨区域进度、星星币、命数、分数和单格储备道具 |
| 奇诺比奥之家 | 大炮、翻牌或宝箱房间 | 根据房间和进门状态显示对应提示、角色与命数 |
| 桃花公主城堡 | 藏宝影片选择与回放 | 大厅提供方向、确定与返回操作，回放时隐藏关卡 HUD |

倾斜和翻腕提示使用 [RG DDS 插图](prop/rgdds/)，沿用游戏原有动画节奏。大炮教学的光圈指向 A 键。

常规关卡使用近景镜头，持续冲刺和螺旋桨飞行时逐渐拉远，暂停时保持镜头状态。首次获得星星币时，图标从上屏飞入下屏。已存档的星星币再次拾取只加分。

### 操作

| 场景 | 按键 | 动作 |
|---|---|---|
| 关卡 | A / B | 跳跃 |
| 关卡 | X / Y | 加速 |
| 关卡 | R | 直接触发摇动判定，保留游戏冷却 |
| 关卡 | Select 或触摸储备格 | 放出储备道具，仍需接住 |
| 大地图 | ＋ / − | 菜单 / 世界选择 |
| 大地图 | Y / X | 查看地图 / 物品箱 |

关卡储备独立于大地图物品箱。重复取得变身道具时可以存一件，超级蘑菇只能填空槽。只有角色可操作时才能取用。正常触旗后，储备可带入下一关。储备道具随当前档位保存。未触发游戏存档就强制退出，会回到上次保存时的状态。

## 构建与升级

[Windows 构建、签名与中文导入](prop/BUILD.md) · [上游说明](README.upstream.md)

1. 准备上游 [v0.5.0 Android arm64 APK](https://github.com/WitherBlitz/NSMB-Wii-Recompilation/releases/tag/v0.5.0)。用 `prop/build.py --dual` 构建并自行签名。独立包名为 `com.wither.nsmbw.rgdds`。
2. 用自备的美版 Rev 1（E1）和兼容汉化资源运行 `prop/build_zh.py --dual`，生成带双屏布局的 `import.zip`。本项目使用的汉化资源移植自 NVIDIA SHIELD 版官方中文，汉化镜像的底版未确认。
3. 可选用 `--ui-font` 指定自备中文字体。将生成的 `ui.ddsfont` 放在应用外部文件目录，与 `game` 文件夹同级。

从原版 test55 至 test58 升级到 test59，或从 Newer test21 升级到 test22，只需用同一密钥签名并覆盖安装。两版都已接入 RG DDS 机身震动，沿用游戏的震动设置。两个版本都修复了“准备完成”切换按钮时整页重新淡入的问题。

从更早版本升级到 test55 前请备份存档和游戏数据。使用同一签名覆盖安装 APK，并重新生成双屏导入包。使用自选字体时请同步更新 ui.ddsfont。从 test51 升级需一并更新大地图菜单、城堡出口和掌机提示资源，详见构建说明第 35 至 38 节。断开下屏后，双屏布局不会自动恢复完整上屏 HUD。

## 验证范围

实机使用固定版本的上游发布库和本仓库的补丁脚本。双屏状态读取见 [course.c](prop/course.c)，下屏绘制见 [CourseScreen.java](prop/CourseScreen.java) 和 [dds_gl.c](prop/dds_gl.c)。完整源码重编路径仍需单独验证。

[路线测试](prop/RouteTest.java) 覆盖 1-2 的区域切换与支路。对无法识别完整路线的关卡，进度条回退到当前区域。已离线检查九个世界共 32 间奖励屋，并在隔离存档中实测大炮、翻牌和宝箱三类房间。其他关卡的体感提示和多人模式尚未逐一验证。

### 早期延迟测量

[测量方法](prop/measure/README.md) · 以下为 test11 和 test14 的历史数据，原版 test59 和 Newer test22 尚未复测。

| 1-1 出生点中位数 | test11 | test14 |
|---|---:|---:|
| 普通跳离地 | 31.37 ms | 32.53 ms |
| 旋转动作首帧 | 80.30 ms | 34.86 ms |
| 旋转跳离地 | 97.13 ms | 51.64 ms |

用 Android 软件事件和上屏录屏计时，旋转使用与手柄 R 共用判定的 C 键。结果不包含实体按键扫描和液晶面板响应。每版测试 12 次旋转和 24 次普通跳。

## 许可与数据

保留上游 [GPLv3](LICENSE)、[署名条款](NOTICE.md) 和 [第三方声明](THIRD-PARTY-NOTICES.md)。上游源码快照省略了原仓库的 GitHub Actions 工作流。2026 年 12 月的 GirdeniaProp 改动见本仓库提交记录。

请使用自己持有的游戏数据。仓库不提供游戏镜像、汉化资源包、字体及生成字库、个人存档、APK 或签名密钥。
