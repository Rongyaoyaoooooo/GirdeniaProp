# GirdeniaProp

面向 ANBERNIC RG DDS 的《新超级马力欧兄弟 Wii》Android 适配项目。名字取自 Wii 版的螺旋桨蘑菇。当前实机基线为 **test18**。

本项目基于 **WitherBlitz** 与贡献者的 [NSMB Wii Multiplayer Recompilation](https://github.com/WitherBlitz/NSMB-Wii-Multiplayer-Recompilation)，采用 [NSMB-Wii-Recompilation v0.5.0 源码快照](https://github.com/WitherBlitz/NSMB-Wii-Recompilation/tree/e5fce0f26a2229b8ed70357d2d503780235c0eba)。上游基于 patchzyy 与贡献者的 [WiiCompiled](https://github.com/patchzyy/Wiicompiled)。感谢上游完成重编译、运行时和 Android 移植。

## RG DDS 适配

- 上屏使用 1200 × 720 的 5:3 画面，默认隐藏虚拟按键。独立包名为 `com.wither.nsmbw.rgdds`。
- test18 在常规关卡使用近景，持续冲刺和螺旋桨飞行时拉远，暂停时保留镜头状态。放大关卡 HUD、选档和地图等界面。构建 APK 和中文导入包时分别加上 `--handheld`，详见 [掌机适配](prop/BUILD.md#4-掌机适配-test18)。
- 调整按键采样、绘制和回扫等待的先后顺序，让已画完的画面提前提交。
- R 肩键直接触发摇动判定，保留原有冷却和旋转动画。传感器输入继续走体感检测。
- 支持用自备的美版 Rev 1 数据和兼容汉化资源在本地生成中文导入包。汉化版的底版未确认，使用从 NVIDIA SHIELD 版移植的官方中文。运行时以美版 E1 为基础。

## 构建与测试

[Windows 构建与中文导入](prop/BUILD.md) · [实机延迟测量](prop/measure/README.md) · [上游说明](README.upstream.md)

test18 的实机验证采用固定版本的上游 arm64 发布库和本仓库的补丁脚本。仓库同时保留对应的 C++、Java 和预链接改动。动态镜头通过 [handheld.s](prop/handheld.s) 实现。完整源码重编路径尚未通过同等实机验证。下表为早期版本数据，test18 未重新测量延迟。

| 1-1 出生点中位数 | test11 | test14 |
|---|---:|---:|
| 普通跳离地 | 31.37 ms | 32.53 ms |
| 旋转动作首帧 | 80.30 ms | 34.86 ms |
| 旋转跳离地 | 97.13 ms | 51.64 ms |

用 Android 软件事件和上屏录屏计时，旋转使用与手柄 R 共用判定的 C 键。结果不包含实体按键扫描和液晶面板响应。每版测试 12 次旋转和 24 次普通跳。

## 许可与数据

保留上游 [GPLv3](LICENSE)、[署名条款](NOTICE.md) 和 [第三方声明](THIRD-PARTY-NOTICES.md)。上游源码快照省略了原仓库的 GitHub Actions 工作流。2026 年 12 月的 GirdeniaProp 改动见本仓库提交记录。

请使用自己持有的游戏数据。仓库不提供游戏镜像、汉化资源包、个人存档、APK 或签名密钥。
