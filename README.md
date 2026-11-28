# EasyBedwars

EasyBedwars 是一套基于 PaperSpigot 1.8.8 的起床战争服务端配置，含 18 张英文命名的竞技场和大厅 `world`。

## 下载与启动

前往 [V1.0 发布页](https://github.com/Cheerimy-Studio/EasyBedwars/releases/tag/V1.0)，按系统选择 ZIP，并用 `SHA256SUMS.txt` 校验文件。

| 系统 | 完整版 | 精简版 |
| --- | --- | --- |
| Windows x64 | 内置 Corretto 8 | 使用系统 Java 8 |
| Linux x86_64（glibc） | 内置 Corretto 8，首次启动从本地归档解压 | 使用系统 Java 8 |

1. 解压到可写的英文路径。在同意 [Minecraft EULA](https://www.minecraft.net/eula) 后，将解压目录里的 `eula.txt` 改为 `eula=true`。
2. Windows 运行 `start.bat`；Linux 运行 `bash start.sh`。传入 `--check` 可检查 Java 环境。精简版使用 `JAVA_HOME` 或 `PATH` 提供的 Java 8，插件运行库已经在包里。
3. 等待控制台出现 `Done`；默认只监听 `127.0.0.1:21281`。如需局域网联机，请按实际网络设置 `server-ip` 并限制防火墙访问范围。该旧版服务端使用离线模式及 AuthMe，不建议直接暴露到公网。
4. 在控制台输入 `stop` 正常关服。默认最大 Java 堆为 4 GB，可用 `BEDWARS_HEAP` 调整。Linux 完整版的启动脚本需要 Bash、GNU tar 和 coreutils。

完整版不依赖在线下载 Java 或插件支持库；在线皮肤、云扩展等可选功能不属于离线保障范围。推荐用原生 Minecraft 1.8.8 客户端，较新客户端的兼容性未全面验证。压缩包不包含旧玩家的登录数据库、权限数据库、统计或历史日志。公开包也不预置能以控制台或 OP 权限执行的 NPC 指令。

## 构建

本仓库保存发布说明和打包脚本；运行二进制、地图和配置随 Release 提供，不放入 Git 历史。`tools/build_release.py` 使用已准备且经过审核的服务端目录、已解压的 Windows JDK 8，以及 Linux JDK 8 tar.gz 生成四个 ZIP 和 SHA256 清单（Python 3.12+）：

```text
python -I tools/build_release.py SERVER_DIR WINDOWS_JDK_DIR LINUX_JDK_TAR OUTPUT_DIR
```

第三方组件各自适用原许可；随包保留原有署名和许可文件。EasyBedwars 不是 Mojang、Microsoft、Paper 或任何插件作者的官方发布。
