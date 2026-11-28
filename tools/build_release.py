"""Package the prepared server into four release archives; requires Python 3.12+."""
import argparse
import hashlib
import pathlib
import stat
import zipfile

VARIANTS = [('Windows', True), ('Windows', False), ('Linux', True), ('Linux', False)]


def bat(full):
    choose = r'set "JAVA=%CD%\jdk8\bin\java.exe"' if full else r'''set "JAVA=java.exe"
if defined JAVA_HOME if exist "%JAVA_HOME%\bin\java.exe" set "JAVA=%JAVA_HOME%\bin\java.exe"'''
    return (r'''@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
if not defined BEDWARS_HEAP set "BEDWARS_HEAP=4G"
__CHOOSE__
"%JAVA%" -version 2>&1 | findstr /L /C:"1.8.0" >nul
if errorlevel 1 (
    echo [ERROR] A working Java 8 runtime is required. Read README.txt.
    exit /b 1
)
if /i "%~1"=="--check" (
    "%JAVA%" -version
    exit /b
)
if not exist server.jar exit /b 1
"%JAVA%" -Xms1G "-Xmx%BEDWARS_HEAP%" -XX:+UseG1GC -Dfile.encoding=UTF-8 -Dsun.stdout.encoding=UTF-8 -Dsun.stderr.encoding=UTF-8 -jar server.jar nogui
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" echo [ERROR] Java exited with code %RC%. Check the console and logs.
exit /b %RC%
'''.replace('__CHOOSE__', choose).replace('\n','\r\n')).encode('ascii')


def shell(full):
    choose = r'''[ "$(uname -s)" = Linux ] && [ "$(uname -m)" = x86_64 ] || {
    echo 'The bundled JDK requires Linux x86_64 (glibc).' >&2; exit 1;
}
JAVA="$PWD/jdk8/bin/java"
if [ ! -x "$JAVA" ]; then
    [ ! -e jdk8 ] || { echo 'An incomplete jdk8 already exists; move it aside first.' >&2; exit 1; }
    sha256sum -c jdk8-linux.tar.gz.sha256
    tmp=$(mktemp -d "$PWD/.jdk8.XXXXXX")
    trap 'rm -rf -- "$tmp"' EXIT
    tar -xzf jdk8-linux.tar.gz --strip-components=1 -C "$tmp"
    [ -x "$tmp/bin/java" ] || { echo 'Bundled JDK extraction failed.' >&2; exit 1; }
    mv -T -- "$tmp" jdk8
    trap - EXIT
fi''' if full else r'''JAVA=java
if [ -n "${JAVA_HOME:-}" ] && [ -x "$JAVA_HOME/bin/java" ]; then JAVA="$JAVA_HOME/bin/java"; fi'''
    return (r'''#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
__CHOOSE__
version=$("$JAVA" -version 2>&1) || { printf '%s\n' "$version" >&2; exit 1; }
if [[ "$version" != *'version "1.8.0'* ]]; then
    echo 'Java 8 is required; set JAVA_HOME or PATH.' >&2; exit 1
fi
if [ "${1:-}" = --check ]; then printf '%s\n' "$version"; exit 0; fi
[ -f server.jar ] || { echo 'Missing server.jar.' >&2; exit 1; }
exec "$JAVA" -Xms1G "-Xmx${BEDWARS_HEAP:-4G}" -XX:+UseG1GC -Dfile.encoding=UTF-8 -Dsun.stdout.encoding=UTF-8 -Dsun.stderr.encoding=UTF-8 -jar server.jar nogui
'''.replace('__CHOOSE__', choose) + '\n').encode('ascii')


def readme(platform, full):
    cmd = 'start.bat' if platform == 'Windows' else 'bash start.sh'
    runtime = ('内置 Windows x64 Corretto 8。' if platform == 'Windows' else
               '内置 Linux x86_64（glibc）Corretto 8；首次执行脚本时会校验并自动解压本地 JDK。需要 bash、GNU tar 和 coreutils。') if full else '未内置 Java；先安装 64 位 Java 8，并通过 JAVA_HOME 或 PATH 指向它。插件所需支持库已经随包提供。'
    return (f'EasyBedwars V1.0 · {platform} {"完整离线版" if full else "精简版"}\n\n'
            f'{runtime}\n解压到可写的纯英文路径，在目录内运行 {cmd}。用 {cmd} --check 检查 Java 版本。\n'
            '阅读 Minecraft EULA 后同意才可开服。控制台出现 Done 后再连接，输入 stop 正常停服。\n'
            '默认端口 21281，默认最大堆 4G（BEDWARS_HEAP 可改）。包含 18 张地图和大厅。\n'
            '服务端保持 offline-mode（online-mode=false），AuthMe 在首次运行时新建本地登录库。建议仅在受信任的局域网内运行。\n'
            '旧版核心和 ViaVersion 兼容构建可能发出版本警告；不承诺现代客户端兼容。某些可选功能（例如云扩展、在线皮肤）需要网络。\n'
            '首次开服会正常生成日志、会话锁和数据库；不要删除 Citizens/lib 与 LuckPerms/libs。\n'
            '第三方组件各自适用其原许可；本包不代表 Mojang、Microsoft、Paper 或插件作者。\n').encode('utf-8-sig' if platform == 'Windows' else 'utf-8')


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def add_tree(z, source, prefix):
    for p in sorted(source.rglob('*')):
        if p.is_symlink() or p.is_junction():
            raise ValueError(f'Refusing linked entry: {p}')
        if p.is_file():
            name = p.relative_to(source).as_posix()
            mode = zipfile.ZIP_STORED if p.suffix.lower() in {'.jar', '.zip', '.gz'} else zipfile.ZIP_DEFLATED
            z.write(p, f'{prefix}/{name}', compress_type=mode, compresslevel=3)


def add_bytes(z, name, data, mode=0o644):
    item = zipfile.ZipInfo(name)
    item.create_system = 3
    item.external_attr = (stat.S_IFREG | mode) << 16
    item.compress_type = zipfile.ZIP_DEFLATED
    z.writestr(item, data)


def verify(out, top, platform, full, linux_sha):
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        paths = [p.removeprefix(top + '/') for p in z.namelist()]
        assert len(paths) == len(set(paths)) and all(p.isascii() for p in paths)
        assert len([p for p in paths if p.count('/') == 1 and p.endswith('/level.dat')]) == 19
        assert len([p for p in paths if p.startswith('plugins/') and p.count('/') == 1 and p.endswith('.jar')]) == 16
        assert len([p for p in paths if p.startswith('plugins/BedwarsRel/games/') and p.endswith('/game.yml')]) == 18
        for prefix, count in [('plugins/Citizens/lib/', 35), ('plugins/LuckPerms/libs/', 20)]:
            assert sum(p.startswith(prefix) and p.endswith('.jar') for p in paths) == count
        for bad in ('session.lock', '.log', '.db', 'level.dat_old', 'level.dat_mcr', 'ops.json', 'usercache.json'):
            assert not any(p.lower().endswith(bad) for p in paths if not p.startswith('jdk8/')), bad
        assert ('jdk8/bin/java.exe' in paths) == (platform == 'Windows' and full)
        assert ('jdk8-linux.tar.gz' in paths) == (platform == 'Linux' and full)
        if platform == 'Linux':
            assert (z.getinfo(top + '/start.sh').external_attr >> 16) & 0o777 == 0o755
            if full:
                with z.open(top + '/jdk8-linux.tar.gz') as f:
                    assert hashlib.file_digest(f, 'sha256').hexdigest() == linux_sha
    print(f'{out.name}: {out.stat().st_size:,} bytes, {len(paths)} files', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('server', 'win_jdk', 'linux_jdk_tar', 'output'):
        parser.add_argument(key, type=pathlib.Path)
    a = parser.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    linux_sha = digest(a.linux_jdk_tar)
    checksums = []
    for platform, full in VARIANTS:
        top = f'EasyBedwars-{platform}-x64-{"Full-Offline" if full else "Minimal"}'
        path = a.output / (top + '.zip')
        tmp = path.with_suffix('.tmp')
        if path.exists() or tmp.exists():
            raise FileExistsError(path)
        with zipfile.ZipFile(tmp, 'x') as z:
            add_tree(z, a.server, top)
            add_bytes(z, top + '/README.txt', readme(platform, full))
            if platform == 'Windows':
                add_bytes(z, top + '/start.bat', bat(full))
                if full:
                    add_tree(z, a.win_jdk, top + '/jdk8')
            else:
                add_bytes(z, top + '/start.sh', shell(full), 0o755)
                if full:
                    z.write(a.linux_jdk_tar, top + '/jdk8-linux.tar.gz', compress_type=zipfile.ZIP_STORED)
                    add_bytes(z, top + '/jdk8-linux.tar.gz.sha256', (linux_sha + '  jdk8-linux.tar.gz\n').encode('ascii'))
        verify(tmp, top, platform, full, linux_sha)
        tmp.rename(path)
        checksums.append(f'{digest(path)}  {path.name}\n')
    (a.output / 'SHA256SUMS.txt').write_text(''.join(checksums), encoding='ascii', newline='\n')


if __name__ == '__main__':
    main()
