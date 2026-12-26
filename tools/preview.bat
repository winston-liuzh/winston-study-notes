@echo off
chcp 65001 >nul
cd /d "%~dp0.."
echo 正在启动「温斯顿学习笔记」本地预览（自动合并 public + private 笔记）...
echo 访问地址: http://127.0.0.1:8080/
start "" http://127.0.0.1:8080/
python -m http.server 8080 --bind 127.0.0.1
