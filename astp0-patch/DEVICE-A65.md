# 小米电视 A65（MiTV-ASTP0）实机摸底

记录 2026-12-02 在一台 A65 上的完整勘察结果，供同型号参考。所有数据来自 `adb shell`。

## 硬件与系统

| 项 | 值 |
|---|---|
| 型号 | `MiTV-ASTP0`（A65 系列，代号 `mulan`） |
| 固件指纹 | `Xiaomi/mulan/mulan:9/PPR1.180610.011/3982:user/release-keys` |
| 打包日期 | 2024-07-04 |
| SoC | Amlogic，`armeabi-v7a`（32 位），4 核 |
| 内存 | 2 GB（开机后可用约 780 MB） |
| 存储 | /data 25 GB，出厂占用约 6.3 GB |
| 分辨率 | 1920×1080，density 320 |
| Root | 无（`ro.secure=1`，无 su） |
| 桌面 | `com.mitv.tvhome`（PatchWall） |
| 屏保 | `com.xiaomi.tv.gallery`（画报，广告位） |

包总数 **78 个**，其中带 LAUNCHER 的只有 **11 个** —— 这台机器本身已经算干净，
预装垃圾主要在「画报 / 短视频 / 购物插件 / 推送 / 遥测」。

## 关键 adb 事实

| 命令 | 结果 |
|---|---|
| `cmd package set-home-activity` | 返回 Success，**但 Home 键仍进小米桌面**（固件硬忽略） |
| `settings put system start_3rd_app <pkg>` | 有效：小米桌面在开机时通过 **CATEGORY_INFO** 拉起该包的入口 |
| `settings get system start_3rd_app` | 重启后被清空（说明确实被消费过） |
| `pm uninstall --user 0 <pkg>` | 对 `can_be_deleted` 白名单内的包有效，其余多数也能成功 |
| `pm disable-user --user 0 <pkg>` | 全部有效，可 `pm enable` 还原 |
| 完整重启后 | **5555 端口被固件关闭**，需在「开发者选项 → ADB 调试」重新打开并重新授权 |

## 实测可安全处置的包

### 卸载（`pm uninstall --user 0`）

| 包名 | 实际是什么 |
|---|---|
| `com.mitv.shoplugin` | 购物插件（阿里妈妈/淘宝 SDK，注册 `tbopen` scheme） |
| `com.xiaomi.tv.gallery` | 画报，待机屏保广告 |
| `com.duokan.videodaily` | 多看短视频（首页信息流） |
| `com.cibn.tv` | 优酷 TV（入口 `com.youku.tv.home`） |
| `com.newtv.cboxtv` | 未来电视 / 新视听 |
| `com.xiaomi.gamecenter.sdk.service.mibox` | 游戏中心 SDK |

### 冻结（`pm disable-user --user 0`）

| 包名 | 作用 |
|---|---|
| `com.xiaomi.mitv.upgrade` | 系统更新（防 OTA 装回） |
| `com.xiaomi.mitv.tvpush.tvpushservice` | 广告推送（两个常驻进程） |
| `com.miui.tv.analytics` / `com.miui.analytics` | 遥测上报 |
| `com.mitv.cloudcontrol` | 云端控制中心 |
| `com.xiaomi.mitv.healthdiagnosis` | 健康诊断（售后） |
| `com.xiaomi.mitv.karaoke.service` | 卡拉 OK 服务 |

### 必须保留

`com.xiaomi.mitv.systemui`、`com.xiaomi.mitv.settings`、`com.xiaomi.setupwizard`（恢复出厂后配网要用）、
`com.xiaomi.mitv.tvplayer`（直播）、`com.mitv.codec.update`（解码器）、`mitv.service`、`com.droidlogic.*`

### 系统自带的「可卸载白名单」

`settings list system | grep can_be_deleted` 会给出 16 个包，是小米自己允许用户卸载的，
本机实际装了其中 5 个（音乐 / 相册 / 录屏 / 画报 / 短视频）。

## 广告来源对照

| 广告位 | 来源 | 处置 |
|---|---|---|
| 开机广告 | `sys.bootad.playing` 机制 + tvhome | 换桌面 / 卸画报后不再出现 |
| 待机画报 | `com.xiaomi.tv.gallery` | 卸载 |
| 首页信息流 / 购物位 | tvhome + `com.mitv.shoplugin` | 换桌面 + 卸载 |
| 推送通知 | `tvpush` | 冻结 |
| 第三方 App 前贴片 | `3rd_app_show_loading_page`（系统里登记了 8 个 App） | 不装就没有 |

## 还原命令

```sh
adb shell pm enable com.xiaomi.mitv.upgrade
adb shell cmd package install-existing --user 0 com.xiaomi.tv.gallery
adb shell settings delete system start_3rd_app
```
