# MCLG 官网

[MCLG 主页](https://mclg-mac.aloftcord.chatgpt.site/) 的静态页面、版本历史和下载构建工具。源码位于 src，样式和脚本在构建时内联。分发文件单独管理。

使用 Python 3 和 Node.js 20 或更高版本。默认从相邻 releases 目录读取文件，可用环境变量 MCLG_RELEASES 指向其他发布目录。版本号由 data/releases.json 指定。

```text
releases/
  macOS/2.8.8/    MCLG.dmg, MCLG.jar, latest.txt, notes.txt, manifest.json
  iOS/0.2.6/      MCLG-Horizon.ipa, release.sha256
  iOS/0.1/        MCLG-iOS-0.1.ipa, MCLG-Fabric-1.16.5.zip
```

```sh
python3 scripts/build.py
node tests/verify-ios.cjs
```

生成的 dist 包含网站和经过校验的下载文件。测试模拟截断、重试、保存与内容比对。构建不会在线发布。正式更新时由签名流程传入 --mac-version 和 --archive，并使用启动器核对更新签名。只允许向已经核实的公开站点同步。

Mac 主下载为 MCLG.dmg，MCLG.jar 供原有启动器更新。构建时核对 DMG 格式和发布清单 SHA-256，同版本不能修改安装包。当前白名单共 18 个公开文件。
