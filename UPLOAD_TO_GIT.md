# 到底上传什么到 Git

完成整理后，上传整个 `cybersnake_project_archive` 目录，而不是只挑 Markdown，也不要直接上传未经清理的原始工作区。

Git 仓库应包含：

```text
README.md / README.zh-CN.md    # 项目入口
01–06 结项文档目录             # 项目历史、算法、实验和发布说明
software/                      # 六车仿真与三车实车验证代码
configs/                       # 脱敏后的示例配置
examples/                      # 少量经过审核的证据
tests/                         # 位于各软件子项目内的自动测试
.gitignore                     # 防止私钥、缓存和运行数据误传
```

不要上传：

- SSH 私钥、公钥和密码；
- 真实内网 IP、用户名和个人电脑绝对路径；
- `.venv`、`__pycache__`、`.pyc`；
- 重复的 wheel、ZIP 和临时交接包；
- 全部原始 JSONL、RAW10 或无筛选扫描帧；
- 未经审核的大视频和实验室背景照片。

PPT、PDF、图片和视频也可以放 Git，但大文件会使仓库臃肿。建议主仓库只保留最终海报或少量关键图，完整视频和大体积材料放 GitHub Release 或网盘，并在 README 中链接。

## 上传前还要决定

- 仓库是公开还是私有；
- 采用 MIT、Apache-2.0 等开源许可证，还是暂时保留全部权利；
- 项目作者、学校和团队成员如何署名；
- 最终海报和实验照片是否获得公开许可。

没有明确许可证时，其他人默认没有复制、修改和再发布代码的授权。

## GitHub 上传命令模板

先在 GitHub 创建一个空仓库，再在 Terminal 中执行：

```bash
cd "$HOME/Downloads/cybersnake_project_archive"
git init
git add .
git status
git commit -m "Initial CyberSnake research prototype release"
git branch -M main
git remote add origin https://github.com/YOUR_ACCOUNT/YOUR_REPOSITORY.git
git push -u origin main
```

运行 `git add .` 前必须再次确认目录中不存在私钥、真实密码和不希望公开的照片。
