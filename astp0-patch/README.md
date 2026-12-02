# A65 适配补丁（MiTV-ASTP0）

上游 `XiaomiControls.enabled()` 写成：

```java
static boolean enabled() {
    return "MiTV-MTSU0".equals(Build.MODEL);
}
```

只有 MiTV-MTSU0 走完整小米分支。在 **小米电视 A65（`MiTV-ASTP0`，代号 mulan，Android 9 / 固件 3982）** 上的实测后果：

| 功能 | 未打补丁 | 打了补丁 |
|---|---|---|
| 开机自动进入（`start_3rd_app` 钩子） | `GuiZangBoot: 当前机型未适配，已跳过` | 入口放行，开关可开启 |
| PS5 / Apple TV（HDMI 直达） | 点击无效 | 走 `com.xiaomi.mitv.tvplayer` EXT SRC（信号源 23/24），**未验证** |
| 「小米原桌面」 | 点击无效 | 组件可拉起（已实测） |
| 「其他信号源」 | 点击无效 | 发送 `INPUTSOURCE_POPUP` 广播 |
| 英文包名 → 中文名映射 | 不生效 | 生效 |

## 补丁做了什么

1. 在 `classes*.dex` 里把 `MiTV-MTSU0` 等长替换成 `MiTV-ASTP0`（10 字节 → 10 字节，不移动任何偏移）
2. 重算每个 dex 头的 **SHA-1（offset 12）** 和 **Adler-32（offset 8）**
   —— 漏掉这步会得到 `Failure to verify dex file ... Bad checksum`，应用启动即崩
3. 删掉原 `META-INF` 签名，用本地证书重签（v1）

## 用法

```powershell
pip install --upgrade pip   # 无需第三方库，只用标准库
python astp0-patch\patch-apk.py guizang-tv-v0.3.0.apk
adb uninstall io.github.op7418.guizangtv
adb install guizang-tv-v0.3.0-MiTV-ASTP0.apk
```

第一次运行会自动生成 `astp0-signing.jks`（口令 `guizang123`，别名 `guizang`）。

## 打完补丁还要在电视上做两件事

1. **设为开机应用**（卸载会清空应用数据，重装后要重做）：

   ```sh
   adb shell settings put system start_3rd_app io.github.op7418.guizangtv
   ```

   然后在 归藏 → 设置 → 电视与启动 → 开机自动进入 → 开启，
   面板应显示「系统入口：已配置」。

2. **重配首页**：设置 → 首页内容，隐藏用不了的入口，添加常用应用。

## 已知限制

- 签名变了，**不能覆盖安装官方版**，必须先 `adb uninstall`
- 只签名 v1，适合 Android 9 这类老固件
- Home 键仍然回小米桌面：小米固件硬忽略 `cmd package set-home-activity`，
  想让 Home 键进归藏只能 `pm disable-user com.mitv.tvhome`（有风险，自己权衡）
- 开机动画「享受科技…」在只读 /system 里，不 root 无法改

## 上游更新后

```powershell
git fetch upstream
python astp0-patch\patch-apk.py <新版本.apk>
```

如果 `patch-apk.py` 报「没找到目标字符串」，说明上游改了 `XiaomiControls`，
把 `--old` 换成新的机型常量，或者重新读一遍 `app/src/main/java/.../XiaomiControls.java`。

本补丁基于 MIT 许可的上游代码，保留 `LICENSE` 与 `NOTICE.md`。
