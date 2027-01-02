"""为 macOS 和 Windows 安装项目本地环境，检查有声样片。"""

import argparse
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
import zipfile


ROOT = Path.cwd()
TOOLS = ROOT / ".cache/studio"
ENGINE = ROOT / "vendor/town-story-engine"
UPSTREAM = "709befbdfc002d8065014fffa1e86fe174f5b930"
BASE_ASSETS = (
    "LICENSE",
    "assets/avatars_classic/mia",
    "assets/avatars_classic/red",
    "assets/generated/faces",
    "bounce/core",
    "bounce/moves",
    "bounce/camera",
    "bounce/tools/grade.py",
)
BLENDER_ASSETS = ("blender/rbx_import.py", "blender/props.py", "bounce/render")
ASSETS = BASE_ASSETS + BLENDER_ASSETS
# https://download.blender.org/release/Blender5.3/blender-5.3.1.sha256
BLENDER_URL = "https://download.blender.org/release/Blender5.3/"
BLENDER_ARCHIVES = {
    "arm64": (
        "blender-5.3.1-macos-arm64.dmg",
        "06033f8b57a87dc29cd93ad0046cb9b8aabfdcc7f03414bf31d652670da7288f",
    ),
    "win64": (
        "blender-5.3.1-windows-x64.zip",
        "7545c1e6e505297e8ba63d2cd6939daeba6c90c91946a8f6b7ef741e334b8005",
    ),
}
FONT = "https://raw.githubusercontent.com/google/fonts/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/notosanssc/"
WINDOWS = os.name == "nt"
EXE = ".exe" if WINDOWS else ""


def run(*args, capture=False):
    result = subprocess.run(
        args, stdout=subprocess.PIPE if capture else None, check=True, stdin=subprocess.DEVNULL
    )
    if capture:
        return result.stdout.decode("utf-8", "replace").strip()


def fetch(url, destination, digest):
    if destination.is_file() and hashlib.sha256(destination.read_bytes()).hexdigest() == digest:
        return
    print("Downloading", url)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        download = Path(temp) / "download"
        run(
            "curl" + EXE,
            "-fsSL",
            "--proto",
            "=https",
            "--retry",
            "3",
            "--connect-timeout",
            "25",
            "-o",
            download,
            url,
        )
        with download.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"SHA-256 mismatch for {url}")
        os.replace(download, destination)


def extract_engine(temp, parts):
    archive = temp / "engine.tar.gz"
    fetch(
        "https://codeload.github.com/CocajolaOffical/town-story-engine/tar.gz/" + UPSTREAM,
        archive,
        "81beeff45b0b1fbe4ef03e9a57c899a4126f249c88f479f53a0139e87f752c43",
    )
    base = temp / ("town-story-engine-" + UPSTREAM)
    with tarfile.open(archive) as tar:
        for member in tar:
            if not member.isfile() or not member.name.startswith(base.name + "/"):
                continue
            name = member.name[len(base.name) + 1 :]
            if any(name == p or name.startswith(p + "/") for p in parts):
                tar.extract(member, temp, filter="data")
    return base


def upstream():
    if (ROOT / ".git").exists():
        path = ENGINE.relative_to(ROOT).as_posix()
        entry = run("git", "ls-tree", "HEAD", path, capture=True).split()
        if entry[:3] != ["160000", "commit", UPSTREAM]:
            raise ValueError("Unexpected upstream revision. Existing checkout left untouched.")
        if not (ENGINE / ".git").exists():
            run("git", "submodule", "update", "--init", "--", path)
        if run("git", "-C", ENGINE, "rev-parse", "HEAD", capture=True) != UPSTREAM or run(
            "git", "-C", ENGINE, "status", "--porcelain", capture=True
        ):
            raise ValueError("Upstream checkout was modified. Use a new directory.")
    elif not ENGINE.exists() or not any(ENGINE.iterdir()):
        # 首次归档安装一起提取骨架、动作、场景和调色文件。
        ENGINE.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ENGINE.parent) as temp:
            base = extract_engine(Path(temp), ASSETS)
            if ENGINE.exists():
                ENGINE.rmdir()
            base.rename(ENGINE)
    for part in BASE_ASSETS:
        if not (ENGINE / part).exists():
            raise ValueError(f"Incomplete upstream files ({part}). Use a new target directory.")


def blender_assets():
    # 归档安装的旧项目缺少场景模块。只补缺失文件，不改动已有内容或 Git 子模块。
    required = (
        "blender/rbx_import.py",
        "blender/props.py",
        "bounce/render/sets.py",
        "bounce/render/sets_school.py",
    )
    if all((ENGINE / part).is_file() for part in required):
        return
    if (ROOT / ".git").exists() or (ENGINE / ".git").exists():
        raise ValueError("Incomplete Blender files in the upstream checkout.")
    with tempfile.TemporaryDirectory(dir=ENGINE.parent) as temp:
        base = extract_engine(Path(temp), BLENDER_ASSETS)
        if not all((base / part).is_file() for part in required):
            raise ValueError("Incomplete Blender assets in the upstream archive.")
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            target = ENGINE / path.relative_to(base)
            if os.path.lexists(target):
                continue
            if target.parent.resolve() != ENGINE.parent.resolve() / target.parent.relative_to(
                ENGINE.parent
            ):
                raise ValueError("Unexpected link in the vendor directory.")
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as output:
                output.write(path.read_bytes())


def unpack_windows(archive, folder):
    # 去掉归档根目录，缩短 Windows 内置 Python 库的路径。只接受官方目录下的普通相对路径。
    if os.name == "nt":
        path = str(folder.resolve())
        if not path.startswith("\\\\?\\"):
            folder = Path("\\\\?\\UNC\\" + path[2:] if path.startswith("\\\\") else "\\\\?\\" + path)
    with zipfile.ZipFile(archive) as package:
        for entry in package.infolist():
            if entry.is_dir():
                continue
            root, *parts = entry.filename.split("/")
            if (
                root != archive.stem
                or not parts
                or any(not p or p.endswith((".", " ")) or ":" in p or "\\" in p for p in parts)
            ):
                raise ValueError("Unexpected path in Blender archive.")
            target = folder.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with package.open(entry) as source, target.open("xb") as output:
                shutil.copyfileobj(source, output)


def unpack_macos(archive, folder):
    mount = archive.parent / "volume"
    mount.mkdir()
    run(
        "/usr/bin/hdiutil", "attach", archive, "-readonly", "-nobrowse", "-noautoopen", "-mountpoint", mount
    )
    try:
        run("/usr/bin/ditto", mount / "Blender.app", folder / "Blender.app")
    finally:
        run("/usr/bin/hdiutil", "detach", mount)


def install_blender(arch):
    target = TOOLS / "blender"
    if os.path.lexists(target):
        raise FileExistsError(f"Existing directory left untouched: {target}")
    name, digest = BLENDER_ARCHIVES[arch]
    with tempfile.TemporaryDirectory(dir=TOOLS) as temp:
        archive = Path(temp) / name
        fetch(BLENDER_URL + name, archive, digest)
        staged = Path(temp) / "app"
        staged.mkdir()
        if arch == "win64":
            unpack_windows(archive, staged)
            exe = Path("blender.exe")
        else:
            unpack_macos(archive, staged)
            exe = Path("Blender.app/Contents/MacOS/Blender")
        version = subprocess.check_output([staged / exe, "--version"], stdin=subprocess.DEVNULL, timeout=30)
        if b"Blender 5.3.1" not in version.splitlines():
            raise ValueError("Unexpected Blender version.")
        if os.path.lexists(target):
            raise FileExistsError(f"Existing directory left untouched: {target}")
        staged.rename(target)
    return target / exe


def prepare_blender(arch, find_blender):
    executable = find_blender()
    if not executable and arch not in BLENDER_ARCHIVES:
        raise ValueError("此平台没有自动安装包，请提供可用的 Blender 5.x 或设置 BLENDER。")
    blender_assets()
    if not executable:
        executable = install_blender(arch)
    os.environ["BLENDER"] = str(executable)
    print("Blender ready:", executable)


def windows_runtime(bin_dir, python_home, packages):
    # Windows 可能缺少全局 VC 运行库。从托管的 CPython 与固定版本的 NumPy 中
    # 取出附带的微软动态库，放在项目内部使用。
    espeak = packages / "espeakng_loader"
    (cpp,) = (packages / "numpy.libs").glob("msvcp140-*.dll")
    for source, target in (
        (python_home / "vcruntime140.dll", bin_dir / "vcruntime140.dll"),
        (python_home / "vcruntime140_1.dll", espeak / "vcruntime140_1.dll"),
        (cpp, espeak / "msvcp140.dll"),
    ):
        if not target.exists():
            shutil.copyfile(source, target)


def configure(check_only=False):
    bin_dir = Path(sys.executable).parent
    if not bin_dir.parent.samefile(TOOLS / "venv"):
        raise ValueError("Run install-preview.sh or install.ps1 to provision Python.")
    os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ["PATH"]
    os.environ["PYTHONUTF8"] = "1"
    for key in ("PYTHONPATH", "PYTHONHOME", "IMAGEIO_FFMPEG_EXE", "TOWN_FONT"):
        os.environ.pop(key, None)
    upstream()
    run(
        TOOLS / ("uv" + EXE),
        "--no-config",
        "pip",
        "install",
        "--python",
        sys.executable,
        "--only-binary",
        ":all:",
        "-r",
        ROOT / "requirements.txt",
    )
    if WINDOWS:
        import ctypes
        import espeakng_loader

        windows_runtime(bin_dir, Path(sys.base_prefix), Path(sysconfig.get_path("platlib")))
        ctypes.CDLL(espeakng_loader.get_library_path())
    arch = "win64" if WINDOWS else platform.machine().lower()
    # 安装器以 python -I 启动。复用正式渲染入口的版本检查和路径发现。
    sys.path.insert(0, str(ROOT))
    from studio.eevee import find_blender

    if check_only and arch not in BLENDER_ARCHIVES and not find_blender():
        print("本机缺少兼容的 Blender，预检只检查模型、剧本与音视频工具。")
    else:
        prepare_blender(arch, find_blender)
    fetch(
        FONT + "OFL.txt",
        TOOLS / "NotoSansSC-LICENSE.txt",
        "1c05c68c34f9708415aada51f17e1b0092d2cea709bf4a94cd38114f9e73d7d9",
    )
    fetch(
        FONT + "NotoSansSC%5Bwght%5D.ttf",
        TOOLS / "NotoSansSC.ttf",
        "a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da",
    )

    import cv2
    import imageio_ffmpeg
    from PIL import ImageFont

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    codecs = run(ffmpeg, "-hide_banner", "-encoders", capture=True)
    if not all(name in codecs for name in ("libx264 ", " aac ")):
        raise ValueError("FFmpeg needs H.264 and AAC encoders.")
    font = ImageFont.truetype(str(TOOLS / "NotoSansSC.ttf"), 32)
    masks = {bytes(font.getmask(ch)) for ch in "扎啤小镇"}
    if len(masks) != 4 or not all(masks):
        raise ValueError("Missing Chinese glyphs.")
    print(f"Studio ready at {ROOT} (Python {platform.python_version()}, OpenCV {cv2.__version__})")
    run(sys.executable, "town.py", "check", "examples/quick.json")
    return ffmpeg


def preview(ffmpeg):
    import imageio_ffmpeg
    import numpy as np

    (ROOT / "output").mkdir(exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="quick-", dir=ROOT / "output"))
    run(
        sys.executable,
        "town.py",
        "render",
        "examples/quick.json",
        "--backend",
        "blender",
        "--tts",
        "--width",
        "360",
        "--out",
        directory,
    )
    video = directory / "video.mp4"
    if not all((directory / name).stat().st_size for name in ("audio.wav", "subtitles.srt", "video.mp4")):
        raise ValueError("Empty video, audio or subtitles.")
    decode = [ffmpeg, "-v", "error", "-xerror", "-i", video]
    frames = imageio_ffmpeg.read_frames(str(video), input_params=["-xerror"])
    try:
        metadata = next(frames)
        if metadata["size"] != (360, 640) or metadata["fps"] != 24 or not sum(1 for _ in frames):
            raise ValueError("Expected a 360 x 640, 24 fps video.")
    finally:
        frames.close()
    pcm = subprocess.check_output([*decode, "-map", "0:a:0", "-ac", "1", "-f", "s16le", "-"])
    if not pcm or np.max(np.abs(np.frombuffer(pcm, "<i2").astype(np.int32))) < 100:
        raise ValueError("The preview has no audible dialogue.")
    print("Preview ready:", video)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, help="Existing project or new directory")
    parser.add_argument(
        "--check-only", action="store_true", help="Install dependencies and check the script only"
    )
    parser.add_argument("--configure", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.configure:
        home = Path(__file__).resolve().parents[3]
        default = ROOT if (ROOT / "town.py").is_file() else Path.home() / "Town-Blender"
        target = (args.target or default).expanduser().resolve()
        if WINDOWS:
            cmd = [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                home / "install.ps1",
                "-Target",
                target,
            ]
        else:
            cmd = ["/bin/sh", home / "install-preview.sh", "--target", target]
        if args.check_only:
            cmd.append("-CheckOnly" if WINDOWS else "--check-only")
        return run(*cmd)
    ffmpeg = configure(args.check_only)
    if not args.check_only:
        preview(ffmpeg)


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        subprocess.SubprocessError,
        tarfile.TarError,
        zipfile.BadZipFile,
        ValueError,
        KeyError,
    ) as error:
        raise SystemExit(f"Setup failed: {error}") from None
