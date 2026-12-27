# 温斯顿学习笔记（winston-study-notes）

个人笔记分享基地，支持**学习笔记、旅游笔记、烹饪笔记、互动工具**多分类扩展，并内置 **public / unlisted / private** 三级可见性分流。

- **在线首页**：https://winston-liuzh.github.io/winston-study-notes/
- **世界树之巅（学习笔记）**：https://winston-liuzh.github.io/winston-study-notes/notes/study/20261210-shm-world-tree/
- **三星堆特辑（学习笔记）**：https://winston-liuzh.github.io/winston-study-notes/notes/study/20260914-sxd-sanxingdui/
- **意大利纵贯侧记（旅游笔记）**：https://winston-liuzh.github.io/winston-study-notes/notes/travel/202409-italy/
- **深港山海徒步志（旅游笔记）**：https://winston-liuzh.github.io/winston-study-notes/notes/travel/sz-hk-hiking/
- **历史地图（互动工具）**：https://winston-liuzh.github.io/winston-study-notes/history-map/

---

## 目录架构

```text
winston-study-notes/
├── index.html                        # 数据驱动总门户（自动渲染分类标签、搜索与卡片）
├── assets/
│   ├── hub.css                       # 门户样式
│   └── hub.js                        # 门户渲染引擎（公网仅展示 public；本机自动合并 private）
├── _shared/                          # 全站笔记共享样式与灯箱脚本（改一处全站生效）
│   ├── note-base.css
│   └── note-base.js
├── data/
│   ├── catalog.json                  # 【公开总清单】登记 public / unlisted 条目
│   ├── catalog.private.example.json  # 私密清单示例模板
│   └── catalog.private.json          # 【仅本机，已被 .gitignore 屏蔽】登记 private 笔记
├── notes/                            # 公开笔记区（按分类平级维护）
│   ├── study/                        # 学习笔记（例：notes/study/20261210-shm-world-tree/）
│   ├── travel/                       # 旅游笔记（例：notes/travel/202409-italy/、sz-hk-hiking/）
│   ├── cooking/                      # 烹饪笔记
│   └── _template/                    # 新笔记一键复用模板
├── private/                          # 【真私密区，已被 .gitignore 屏蔽，永不推送公网】
├── history-map/                      # 历史地图互动工具
└── tools/
    └── preview.bat                   # 双击启动本机预览（同时查看 public + private 笔记）
```

---

## 三级可见性机制（重要安全边界）

| 级别 | 存放位置 | 是否推送到 GitHub | 公网首页是否展示 | 适用场景 |
|---|---|---|---|---|
| `public` | `notes/<分类>/<slug>/` + `data/catalog.json` | 是 | 是 | 公开分享的笔记与作品 |
| `unlisted` | `notes/<分类>/<slug>/` + `data/catalog.json` | 是（仓库公开可见） | **否**（仅凭直达链接访问） | 不放首页、只发链接给朋友看且不涉敏感隐私的内容 |
| `private` | `private/<slug>/` + `data/catalog.private.json` | **否（`.gitignore` 物理拦截）** | **否（仅本机预览合并显示）** | 真正涉及个人隐私的笔记 |

> 注：公开 GitHub 仓库中任何已提交的文件本质上都是公开可读的，因此真正私密的内容必须放在 `private/` 下由 `.gitignore` 阻断提交；如未来需要将私密笔记加密后发到手机远程访问，可在不改现有框架的前提下追加前端 AES-GCM 静态密码页。

---

## 3 步新增一篇笔记

1. 复制 `notes/_template/` 到目标目录（公开笔记放 `notes/study|travel|cooking/<slug>/`，私密笔记放 `private/<slug>/`）。
2. 编辑页面文字与图片（共享 `_shared/note-base.css` 与 `_shared/note-base.js`，无需重复写样式）。
3. 在 `data/catalog.json`（或本机 `data/catalog.private.json`）追加一条 JSON 记录，保存即在首页自动出现。
