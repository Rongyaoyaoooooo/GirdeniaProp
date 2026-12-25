# Newer Wii · RG DDS test22

基于 [Newer Team](https://newerteam.com/wii/) 的 Newer Super Mario Bros. Wii 1.1.1 美版与 [WitherBlitz 及贡献者的 NSMB-Wii-Recompilation](https://github.com/WitherBlitz/NSMB-Wii-Recompilation/tree/e5fce0f26a2229b8ed70357d2d503780235c0eba)。上游项目及 WiiCompiled 的署名和许可见[仓库首页](../README.md)与 [NOTICE](../NOTICE.md)。

独立包名为 `com.wither.nsmbw.rgdds.newer`，版本为 `1.1.1-dds22`。从 test16 升级只需使用相同签名覆盖安装。先备份自己的 Saves 和游戏目录。不要把原版布局或存档直接放到 Newer 包下。

## 下屏主题

test22 通过[共用的机身震动适配](../prop/DdsRumble.java)接收游戏的震动指令。由 test21 覆盖升级时无需重新导入游戏。

test21 在安装包内生成深蓝主题，不需要更新游戏资源。选档、人数、角色、地图与关卡沿用既有触摸范围。[NewerTheme.java](tools/NewerTheme.java) 在加载阶段生成卡片和面板，[theme20.py](tools/theme20.py) 在打包时接入 Android 界面与特效。GL 与 Canvas 共用选中卡片和储备格图层。人数、角色和准备完成页使用同一套标题栏和红金高亮，按按钮尺寸缓存选中图层。大地图的角色头像位于节点上方，菜单与物品按钮按下时显示红金反馈。关卡中金边表示储备格有道具，独立于道具的跳动动画。

## 实机改动

- 复用原版的低延迟输入、镜头、储备道具随档保存和下屏渲染。标题、选档、人数、角色支持直接触摸，三个档位横向排列。切换准备按钮时保留当前页。
- 下屏读取地图节点和玩家位置。上屏模型随一号玩家切换。马力欧的地图资源独有三段切换身体贴图的 PAT0，其他角色沿用各自贴图，跳过专用的绑定和更新。见 [model18.py](tools/model18.py)。
- 路易吉和两位奇诺比奥的单人进关声音条目音量与序列偏移均为零。[voice14.py](tools/voice14.py) 选用角色自己的多人进关语音，构建时检查目标是否为静音占位。马力欧沿用原声。

## 复现环境

这是按本地工作区拆出的移植脚本，依赖指定版本和中间产物。请在仓库外建立工作目录，与 GirdeniaProp 和 Wii-DDS-local 同级。把本目录的 tools 和 runtime.patch 复制进去，在工作目录执行下述步骤。使用 Python 3.11 或以上版本，启用 UTF-8，保留断言。工具链见[原版构建说明](../prop/BUILD.md)和[上游说明](../README.upstream.md)。

| 相对路径 | 需要自行准备的内容 |
|---|---|
| repo | 本仓库干净副本，保留 prop 供中文和双屏脚本引用 |
| source | 个人 Newer 美版 1.1.1 提取目录，含 files 和 sys。DLCodeUS_1.bin 长度为 460824 |
| game-newer | 由上游 newer_prelink.py 流程生成，按 repo/projects/nsmbw/recomp-newer.yml 放置 |
| ../Wii-DDS-local | v0.5.0 arm64 原始 APK、android.jar、E1 和 extracted 原版提取目录、原版双屏中文布局 tilt55/qa/check6/overlay、frontend52/03-coin.wav |
| ../华康海报体w12.ttf | 本地授权字体。更换字体需调整 zh.py |
| test05/ui.ddsfont、frontend/01-icon.png | 自备下屏字库和 64 × 64 图标 |
| tools/android-ndk-r27d、tools/ndk | NDK r27d 和指向同一目录的短路径 |
| repo/Dependencies | 按上游构建说明准备本机依赖 |

## 构建顺序

1. 在工作目录创建 work，准备 .NET 8 Release 版 Translator.Cli。先运行 tools/translate.ps1 生成代码分片。对 repo 副本运行 `git -C repo apply ../runtime.patch`。补丁单独存放，避免影响原版构建。
2. 从工作目录运行以下脚本。文件名数字代表最初引入的阶段，脚本内容对应 test22。每次重新翻译后都需对新生成的分片重新应用适配。

```powershell
$env:PYTHONUTF8 = '1'
$env:ANDROID_BUILD_TOOLS = "$env:ANDROID_HOME/build-tools/35.0.0"
function Invoke-NewerStep([string]$Step) {
    python "tools/$Step.py"
    if ($LASTEXITCODE) { throw $Step }
}
foreach ($step in 'zh','inject','port','extend','native07','boot11','model18','voice14') {
    Invoke-NewerStep $step
}
```

3. 按上游 Android 构建流程配置 repo/runtime，构建目录使用 b2，选择 Ninja、Release、arm64-v8a、android-26、NSMBW_GAME_ID=SMNE03。构建 libmain.so 和 APK 依赖的其他动态库。确保 NDK、图形依赖及翻译产物就绪。
4. 生成双屏资源、导入包和未签名 APK。签名使用自己的密钥，方法见原版说明。可选的 Turnip A22 驱动需另行准备，启动时只接受匹配校验值的 a22.zip。

```powershell
foreach ($step in 'routes','routes07','upper05','map02','art07','pack08') {
    Invoke-NewerStep $step
}
python tools/apk.py 22
if ($LASTEXITCODE) { throw 'Android preparation failed' }
foreach ($step in 'pack12','cards14','pack14','check18','check19') {
    Invoke-NewerStep $step
}
python tools/apk.py 22 finish
```

APK 输出位于 test22，导入包仍沿用 test21。仓库只发布适配源码、翻译文本和检查工具，游戏文件、预链接结果、生成的代码分片、图标、音频、字体、驱动、存档、签名与 APK 均不随附。

## 验证范围

RG DDS 实测四名角色在 1-4 地图节点显示正确，路易吉移动、进入关卡、暂停退出和返回地图正常。test19 实测路易吉进关语音已可听见。未逐一测试水路、全部变身和两位奇诺比奥的实际出声效果。

发布前核对了运行时补丁的 12 个文件，重新生成的 Java、C 和 XML 与本地打包目录一致。检查脚本验证模型资源和四个进关样本。整理后尚未从空目录重新完成全量翻译与打包。
