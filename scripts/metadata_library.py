"""Build the app-local camera metadata library from pinned AOSP and NDK inputs."""

import base64
import concurrent.futures
import hashlib
import os
import platform
from pathlib import Path
import struct
import subprocess
import tempfile
import urllib.request
import zipfile
import zlib

from scripts import toolchain as tc
from scripts.stock_extract import HttpRange

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "patches/oxygenos/metadata"
CACHE = ROOT / ".work/metadata-library"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_file(path, digest):
    return path.is_file() and tc.filehash(path) == digest


def get_sources(spec, directory):
    for name, row in spec["sources"].items():
        path = directory / (name if name.startswith("compat/") else "aosp/" + name)
        require(path.resolve().is_relative_to(directory.resolve()), "Invalid metadata source path")
        if checked_file(path, row["sha256"]):
            continue
        require(not tc.OFFLINE, "Offline mode: missing AOSP source " + name)
        url = (
            "https://android.googlesource.com/platform/"
            + row["project"]
            + "/+/"
            + row["revision"]
            + "/"
            + row["path"]
            + "?format=TEXT"
        )
        with urllib.request.urlopen(url, timeout=30) as response:
            data = base64.b64decode(response.read())
        require(
            hashlib.sha256(data).hexdigest() == row["sha256"], "AOSP source hash mismatch: " + name
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    log = directory / "compat/log/log.h"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_bytes((CONFIG / "log-adapter.txt").read_bytes())


def windows_ndk(spec):
    """Fetch only the required r29 compiler, headers and arm64 API 29 stubs."""
    root = tc.CACHE / "metadata-ndk-r29"
    pins = spec["windows_tool_sha256"]
    essentials = (
        "sysroot/usr/include/stdint.h",
        "sysroot/usr/lib/aarch64-linux-android/29/libc.so",
        "sysroot/usr/lib/aarch64-linux-android/29/liblog.so",
        "lib/clang/21/include/stddef.h",
    )
    if all(checked_file(root / n, h) for n, h in pins.items()) and all(
        (root / n).is_file() for n in essentials
    ):
        return root
    require(not tc.OFFLINE, "Offline mode: missing pinned Android NDK r29")
    root.mkdir(parents=True, exist_ok=True)
    prefix = "android-ndk-r29/toolchains/llvm/prebuilt/windows-x86_64/"
    url = "https://dl.google.com/android/repository/android-ndk-r29-windows.zip"
    with HttpRange(url, spec["windows_archive_size"]) as source, zipfile.ZipFile(source) as archive:
        files = []
        for info in archive.infolist():
            if info.is_dir() or not info.filename.startswith(prefix):
                continue
            rel = info.filename[len(prefix) :]
            selected = (
                rel in pins
                or rel.startswith("sysroot/usr/include/")
                or rel.startswith("sysroot/usr/lib/aarch64-linux-android/29/")
                or rel == "sysroot/usr/lib/aarch64-linux-android/libunwind.a"
                or (
                    rel.startswith("lib/clang/")
                    and (
                        "/include/" in rel
                        or rel.endswith("libclang_rt.builtins-aarch64-android.a")
                        or rel.endswith("/aarch64/libunwind.a")
                    )
                )
            )
            if not selected:
                continue
            path = root / rel
            require(path.resolve().is_relative_to(root.resolve()), "Unsafe NDK ZIP entry")
            if (rel in pins and checked_file(path, pins[rel])) or (
                rel not in pins and path.is_file()
            ):
                continue
            files.append(info)
        # Coalesce neighbouring entries so small header files do not each need a request.
        groups = []
        for info in sorted(files, key=lambda x: x.header_offset):
            end = min(
                source.size,
                info.header_offset + 30 + len(info.filename.encode()) + 65536 + info.compress_size,
            )
            if (
                groups
                and info.header_offset <= groups[-1][1] + 4096
                and end - groups[-1][0] < 64 * 1024 * 1024
            ):
                a, b, entries = groups[-1]
                groups[-1] = (a, max(b, end), entries + [info])
            else:
                groups.append((info.header_offset, end, [info]))
        print(
            "Fetching pinned NDK r29:",
            len(files),
            "files,",
            round(sum(b - a for a, b, _ in groups) / 1048576, 1),
            "MiB",
            flush=True,
        )

        def extract(group):
            a, b, entries = group
            data = source.get(a, b - a)
            for info in entries:
                off = info.header_offset - a
                header = struct.unpack_from("<IHHHHHIIIHH", data, off)
                require(header[0] == 0x04034B50, "Invalid NDK ZIP header")
                start = off + 30 + header[-2] + header[-1]
                raw = data[start : start + info.compress_size]
                require(
                    info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                    "Unsupported NDK ZIP method",
                )
                if info.compress_type == zipfile.ZIP_DEFLATED:
                    raw = zlib.decompress(raw, -15)
                require(
                    len(raw) == info.file_size and (zlib.crc32(raw) & 0xFFFFFFFF) == info.CRC,
                    "NDK ZIP checksum mismatch",
                )
                path = root / info.filename[len(prefix) :]
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_suffix(path.suffix + ".partial")
                tmp.write_bytes(raw)
                tmp.replace(path)

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(extract, groups))
    require(
        all(checked_file(root / n, h) for n, h in pins.items()), "NDK executable SHA-256 mismatch"
    )
    return root


def find_ndk(spec, requested=None):
    system = platform.system()
    suffix = ".exe" if system == "Windows" else ""
    if requested is None and system != "Windows":
        requested = os.environ.get("ANDROID_NDK_HOME") or os.environ.get("ANDROID_NDK_ROOT")
    if requested:
        root = Path(requested).resolve()
        compiler = root / "bin" / ("clang" + suffix)
        if not compiler.is_file():
            matches = list(root.glob("toolchains/llvm/prebuilt/*/bin/clang" + suffix))
            require(len(matches) == 1, "Cannot find NDK clang; specify Android NDK r29 root")
            compiler = matches[0]
            root = compiler.parent.parent
        if system == "Windows":
            require(
                all(checked_file(root / n, h) for n, h in spec["windows_tool_sha256"].items()),
                "Expected official Windows NDK r29 binaries",
            )
    elif system == "Windows":
        root = windows_ndk(spec)
        compiler = root / "bin/clang.exe"
    else:
        raise ValueError("Set ANDROID_NDK_HOME or use --ndk with official Android NDK r29")
    version = subprocess.check_output([str(compiler), "--version"], text=True)
    require(
        "Android (" + spec["clang_build"] + "," in version, "Unexpected NDK clang build; use r29"
    )
    return root, compiler


def compile_library(spec, directory, output, ndk=None):
    get_sources(spec, directory)
    root, compiler = find_ndk(spec, ndk)
    aosp = directory / "aosp"
    tc.run(
        compiler,
        "--target=aarch64-linux-android29",
        "--sysroot=" + str(root / "sysroot"),
        "-shared",
        "-fPIC",
        "-O2",
        "-DNDEBUG",
        "-fvisibility=hidden",
        "-std=c11",
        "-Wall",
        "-Wextra",
        "-Werror",
        "-I" + str(directory / "compat"),
        "-I" + str(aosp / "camera/include"),
        "-I" + str(aosp / "private/camera/include"),
        aosp / "camera/src/camera_metadata.c",
        "-Wl,--no-undefined",
        "-Wl,-soname,libcamera_metadata.so",
        "-Wl,--version-script=" + str(aosp / "camera/libcamera_metadata.map.txt"),
        "-Wl,--build-id=sha1",
        "-Wl,--strip-all",
        "-llog",
        "-ldl",
        "-o",
        output,
    )
    require(
        output.stat().st_size == spec["output_size"]
        and checked_file(output, spec["output_sha256"]),
        "AOSP metadata library differs from verified reference",
    )


def rebuild(original, spec, ndk=None):
    require(
        hashlib.sha256(original).hexdigest() == spec["input_sha256"],
        "Unexpected OEM metadata library preimage",
    )
    CACHE.mkdir(parents=True, exist_ok=True)
    result = CACHE / (spec["output_sha256"] + ".so")
    if not checked_file(result, spec["output_sha256"]):
        with tempfile.TemporaryDirectory(prefix="metadata-", dir=CACHE) as work:
            tmp = Path(work) / "libcamera_metadata.so"
            compile_library(spec, CACHE, tmp, ndk)
            tmp.replace(result)
    print("Verified source-built app-local metadata library", spec["output_sha256"], flush=True)
    return result.read_bytes()
