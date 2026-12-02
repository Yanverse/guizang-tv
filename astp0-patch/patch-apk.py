#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""归藏电视 · 机型白名单补丁(用于 MiTV-ASTP0 / 小米电视 A65)

上游把小米适配写死成 `Build.MODEL == "MiTV-MTSU0"`,非该机型:

- 「开机自动进入」入口直接跳过(日志:GuiZangBoot: 当前机型未适配)
- HDMI 直达、「小米原桌面」、「其他信号源」全部失效

本脚本在 dex 里做等长字符串替换,再修复 dex 头的 SHA-1 / Adler-32,
最后用本地证书重签。不重新编译、不改资源。

用法:
    python patch-apk.py guizang-tv-v0.3.0.apk
    python patch-apk.py guizang-tv-v0.3.0.apk out.apk --model MiTV-ASTP0

然后:
    adb uninstall io.github.op7418.guizangtv
    adb install out.apk

注意:签名变了,不能覆盖安装官方版本;卸载会清掉桌面配置。
"""
import argparse
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import zipfile
import zlib

DEFAULT_OLD = "MiTV-MTSU0"
DEFAULT_NEW = "MiTV-ASTP0"
SIG_SUFFIX = (".SF", ".RSA", ".DSA", ".EC", ".MF")
KEYSTORE_NAME = "astp0-signing.jks"
KEYSTORE_PASS = "guizang123"
KEY_ALIAS = "guizang"

HERE = os.path.dirname(os.path.abspath(__file__))


def find_tool(name: str) -> str:
    """优先 PATH,其次常见的 JDK 安装目录。"""
    found = shutil.which(name)
    if found:
        return found

    candidates = []
    for root in (r"C:\Program Files\Microsoft",
                 r"C:\Program Files\Java",
                 r"C:\Program Files\Eclipse Adoptium",
                 r"C:\Program Files\Android\Android Studio\jbr"):
        if os.path.isdir(root):
            for entry in os.listdir(root):
                candidates.append(os.path.join(root, entry, "bin", name + ".exe"))
    for path in candidates:
        if os.path.isfile(path):
            return path
    raise SystemExit("找不到 %s,请装 JDK(winget install Microsoft.OpenJDK.21)" % name)


def ensure_keystore() -> str:
    path = os.path.join(HERE, KEYSTORE_NAME)
    if os.path.isfile(path):
        return path
    print("首次运行,生成本地签名证书:", path)
    subprocess.check_call([
        find_tool("keytool"), "-genkeypair", "-v",
        "-keystore", path, "-storetype", "JKS", "-alias", KEY_ALIAS,
        "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000",
        "-storepass", KEYSTORE_PASS, "-keypass", KEYSTORE_PASS,
        "-dname", "CN=Local Patch,O=Home,C=CN",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return path


def fix_dex_header(data: bytes) -> bytes:
    """dex 头: offset 8 = adler32(从 offset 12 起), offset 12..32 = sha1(从 offset 32 起)。"""
    buf = bytearray(data)
    buf[12:32] = hashlib.sha1(bytes(buf[32:])).digest()
    buf[8:12] = struct.pack("<I", zlib.adler32(bytes(buf[12:])) & 0xFFFFFFFF)
    return bytes(buf)


def patch(src: str, dst: str, old_s: str, new_s: str) -> int:
    old, new = old_s.encode(), new_s.encode()
    if len(old) != len(new):
        raise SystemExit("替换前后长度必须一致(否则 dex 偏移错乱): %d vs %d"
                         % (len(old), len(new)))
    count = 0
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            name = item.filename
            # 去掉旧签名,否则会变成多签名冲突
            if name.startswith("META-INF/") and name.upper().endswith(SIG_SUFFIX):
                continue
            data = zin.read(name)
            if name.endswith(".dex") and old in data:
                count += data.count(old)
                data = fix_dex_header(data.replace(old, new))
            info = zipfile.ZipInfo(name, item.date_time)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = item.external_attr
            zout.writestr(info, data)
    return count


def sign(apk: str) -> None:
    subprocess.check_call([
        find_tool("jarsigner"),
        "-keystore", ensure_keystore(), "-storepass", KEYSTORE_PASS,
        "-keypass", KEYSTORE_PASS, "-digestalg", "SHA-256",
        "-sigalg", "SHA256withRSA", apk, KEY_ALIAS,
    ], stdout=subprocess.DEVNULL)


def main() -> None:
    ap = argparse.ArgumentParser(description="给归藏电视打机型白名单补丁")
    ap.add_argument("apk", help="官方 release APK")
    ap.add_argument("output", nargs="?", help="输出路径,默认 <原名>-<机型>.apk")
    ap.add_argument("--old", default=DEFAULT_OLD)
    ap.add_argument("--model", default=DEFAULT_NEW)
    args = ap.parse_args()

    out = args.output or "%s-%s.apk" % (os.path.splitext(args.apk)[0], args.model)
    n = patch(args.apk, out, args.old, args.model)
    print("替换 %s -> %s : %d 处" % (args.old, args.model, n))
    if n == 0:
        print("警告: 没找到目标字符串。上游可能改了实现,需要重新读 XiaomiControls.enabled()")
        return
    sign(out)
    print("已签名:", out)
    print("安装(会清空桌面配置):")
    print('  adb uninstall io.github.op7418.guizangtv')
    print('  adb install "%s"' % out)


if __name__ == "__main__":
    main()
