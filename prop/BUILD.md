# test14 构建与中文导入

以下步骤在 Windows x64 的 PowerShell 中操作。游戏提取目录、上游 APK、输出和密钥均放在仓库外。建议在独立 Python 虚拟环境中运行。

## 1. 生成未签名 APK

准备 Python 3.11 或更新版本、JDK 17、Android SDK Platform 35、包含 aapt2、d8 和支持 16 KiB 对齐的 zipalign 的 Android Build Tools，以及 NDK r27d。将 java、jar、javac 和 python 放入 PATH。下列路径按本机安装位置调整。

从 [WitherBlitz 的 v0.5.0 发布页](https://github.com/WitherBlitz/NSMB-Wii-Recompilation/releases/tag/v0.5.0) 取得 `NSMBW-0.5.0-android-arm64.apk`。脚本校验输入 SHA256 `c9d3d7fd488b40f7c238ef5d223f74610d8d76702667a931e4b1e848b20e0116`，地址只适用于该文件。保留 Python 断言，避免使用 -O。

在仓库根目录执行，假定 D:\PropLocal 已存在。

```powershell
python -m pip install -r prop/requirements.txt
$sdk = $env:ANDROID_HOME
$tools = "$sdk\build-tools\35.0.0"
$out = "D:\PropLocal"
python prop/build.py --stock "$out\NSMBW-0.5.0-android-arm64.apk" --ndk "$sdk\ndk\27.3.13750724" --tools $tools --android-jar "$sdk\platforms\android-35\android.jar" --out "$out\prop-unsigned.apk"
```

输出路径需未被占用。构建会重新编译 Java 和资源，应用 [arm64 改动](direct14.s)，并校验 ZIP 及对齐。用自己的密钥签名。首次构建才需创建密钥，后续覆盖更新必须保留原密钥。

```powershell
keytool -genkeypair -keystore "$out\prop.jks" -alias prop -keyalg RSA -keysize 3072 -validity 10000
& "$tools\apksigner.bat" sign --ks "$out\prop.jks" --ks-key-alias prop --out "$out\GirdeniaProp.apk" "$out\prop-unsigned.apk"
& "$tools\apksigner.bat" verify --verbose "$out\GirdeniaProp.apk"
```

本地验证中，未签名 APK 的 31 个文件与实测包中对应条目的内容逐字节一致。可对照解包后的 SHA256，工具链版本变化可能影响 Java 和资源输出。

| 文件 | SHA256 |
|---|---|
| lib/arm64-v8a/libmain.so | `dbd06a3460ac728c71ed8b21cb532cd443558bdffbcdf81768e702efb87f0b3c` |
| classes.dex | `e18af230ef55bbedb70ed89c241909f87d348a07b43751b9e7b14bc36584ff9e` |

## 2. 可选中文导入

从自备镜像提取两套文件。美版目录需含 `sys/main.dol` 和 `files/US/EngUS`，汉化目录需含 `files/CN` 下的 Message、Font 和 Layout。本轮验证的美版 main.dol SHA256 为 `166eb6b7cca21418e316a6cfbf1bfbf0a213eb8f6396d42126a1482bb764a955`。仅盘号相同不能保证资源兼容。

```powershell
$script = (Resolve-Path prop/build_zh.py).Path
New-Item -ItemType Directory -Path "$out\zh-build" -ErrorAction Stop
Push-Location "$out\zh-build"
try {
    python $script "$out\E1" "$out\translated"
} finally {
    Pop-Location
}
```

生成的 `import.zip` 包含完整游戏数据，仅供本地使用。另有 overlay 和 messages.json。脚本检查消息控制码、字形、布局成员和可执行文件，验证时共检查 495 条消息、1189 个归档文件。请从启动器选择生成的 ZIP 导入。首次启动时若应用外部文件目录中已有 import.zip 且游戏目录不存在，也会尝试自动导入。

## 3. 源码路径

[上游构建说明](../projects/nsmbw/BUILDING.md) 描述了完整翻译流程。E1 在运行 prelink_rels.py 时加 `--dds-early-copy` 才会应用提前提交改动。该选项已做预链接检查。源码路径独立保留 16:10 和 5:3，实测发布库补丁复用 16:10 的选项位置。源码和补丁包的设置编号不同。完整源码构建、联机和其他地区版均未完成验证。
