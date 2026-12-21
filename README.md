# 韩语语法检索器 · Korean Grammar Searcher

[中文](#中文简介) · [English](#english-overview) · [한국어](#한국어-소개)

## 产品简介

### 中文简介

**韩语语法检索器（Korean Grammar Searcher）** 是一款可离线运行、面向韩语学习与研究的本机语法检索和原文对照阅读工具。它把你合法持有的扫描版韩语语法书变成私有、可检索的本地知识库：输入韩语语法形式或中文概念，即可按书查看相关词条或论述，再一键打开对应的原书扫描页，用半透明高亮框核对命中位置。它可以在本机浏览器中运行，也可以打包为带原生窗口的 Windows 桌面程序；提供白底词典风界面、独立的搜索结果页、最近搜索、韩语屏幕键盘，以及支持缩放、拖动和翻页的原文查看器。

> **本仓库只含脱敏源代码。** 不包含任何语法书的 PDF、扫描页面、OCR 文本、词条数据、目录译文、检索数据库、模型权重或打包后的 exe。要运行完整检索，需要你自己提供有权使用的资料并在本机建立索引。

### English Overview

**Korean Grammar Searcher** is an offline, privacy-friendly lookup and source-comparison tool for learners and researchers of Korean grammar. It turns scanned Korean grammar books in your lawful possession into a private, searchable local library: enter a Korean grammar form or a Chinese concept, review matching entries or passages grouped by book, and jump straight to the corresponding original scanned page with a translucent highlight marking the hit. It runs either in your local browser or as a native Windows desktop application, featuring a clean white dictionary-style interface, a dedicated search-results page, recent searches, an on-screen Korean keyboard, and a zoomable source viewer with drag and page navigation.

> **This repository contains sanitized source code only.** It does not include or distribute any book PDFs, page scans, OCR text, entry data, translated tables of contents, search databases, model weights, or packaged executables. Full search requires you to provide your own lawfully obtained material and build the index locally.

### 한국어 소개

**Korean Grammar Searcher(한국어 문법 검색기)**는 한국어 문법을 학습하고 연구하는 사용자를 위한 오프라인 로컬 문법 검색 및 원문 대조 읽기 도구입니다. 사용자가 적법하게 보유한 스캔본 한국어 문법서를 비공개로 검색할 수 있는 로컬 지식 베이스로 바꾸어 줍니다. 한국어 문법 형태나 중국어 개념어를 입력하면 책별로 관련 표제어나 논의 부분을 확인할 수 있고, 해당 원서 스캔 페이지로 바로 이동해 반투명 강조 상자로 일치 위치를 대조할 수 있습니다. 로컬 브라우저에서 실행하거나 네이티브 창을 갖춘 Windows 데스크톱 앱으로 패키징할 수 있으며, 깔끔한 흰색 사전 스타일 UI, 독립된 검색 결과 화면, 최근 검색, 화상 한글 키보드, 확대·드래그·페이지 이동을 지원하는 원문 뷰어를 제공합니다.

> **이 저장소에는 비식별화된 소스 코드만 포함되어 있습니다.** 문법서 PDF, 스캔 이미지, OCR 텍스트, 표제어 데이터, 번역된 목차, 검색 데이터베이스, 모델 가중치, 패키징된 실행 파일은 포함되거나 배포되지 않습니다. 전체 검색 기능을 이용하려면 사용자가 적법하게 확보한 자료를 직접 준비하고 로컬에서 색인을 구축해야 합니다.

---

![纯白词典风首页：只有名称、搜索框、韩语屏幕键盘与最近搜索](docs/preview.png)

## 版本

- 当前版本：**v1.0.0**（2026-12-21），首个公开源码发布基线。
- 版本号以仓库根目录的 [VERSION](VERSION) 为准，更新记录见 [CHANGELOG.md](CHANGELOG.md)。
- 版本更新使用语义化版本号与带注释的 Git 标签（如 `v1.0.0`）；每次发布同步更新 `VERSION`、`CHANGELOG.md`、提交说明与 GitHub Release。

## 功能特点

- **纯白词典风界面**：首页只保留名称、搜索框、韩语屏幕键盘和最近搜索；搜索后进入独立结果页，不再把结果铺在首页下方。
- **真正的两頁交互**：结果页有「返回首页」、顶部搜索栏与「修改」；返回首页可看到最近搜索，点击即可再次搜索。刷新后，搜索词、筛选与最近记录仍可恢复。
- **韩语屏幕键盘**：纯前端实现标准 두벌식 自动组合／拆分收音；`Shift` 输入紧音与复合元音，支持退格、清空、检索与键盘折叠。不会韩语输入法也能直接拼词。
- **三书对照搜索**：两本采用词条编排的书按语法点命中条目卡；第三本按章论述的学术专著按原文段落与章节定位。结果按书分栏，可单独筛选。
- **原文是唯一依据**：点开条目或段落即加载原书扫描页，支持缩放、拖动、翻页；命中位置用半透明蓝框标出。OCR 只帮助定位，不替代原文。
- **中文概念 → 韩文术语**：章节型原著支持由你配置「中文概念 → 韩文检索词」的映射；未配置时自动退回普通全文检索。
- **离线桌面版**：一个单文件 exe 内嵌运行所需页面、图片与数据库，启动时只在 `127.0.0.1` 的随机空闲端口开一个私有 HTTP 服务，用系统 Edge WebView2 显示。无外部浏览器、无控制台窗口、无遥测。

## 仓库里有什么

```text
.
├── app.py                    # 标准库 HTTP 服务、检索与 API
├── common.py                 # 路径、书籍元数据、SQLite schema/规范化
├── launch.py                 # 本地网页启动器
├── indexer.py                # PDF → 页面 JPEG、OCR → SQLite
├── ocr_engine.py             # 中韩双模型 OCR 与逐字融合
├── desktop_app.py            # Windows 桌面窗口 + 内嵌私有服务
├── static/                   # 原生 HTML / CSS / JS，无前端构建步骤
├── VERSION                   # 当前版本号（单一来源）
├── CHANGELOG.md              # 版本更新记录
├── tools/                    # 版面探测、标题二次识别、词条抽取等实验脚本
├── packaging/                # 图标/启动图生成、PyInstaller 构建与 runtime hook
├── assets/                   # 项目原创图标与启动画面
├── examples/                 # 可选语料配置的格式示例（占位文本，不是书中数据）
├── requirements.txt          # 完整索引/OCR 环境
├── requirements-desktop.txt  # 桌面窗口和打包依赖
├── LICENSE                   # Apache License 2.0
└── NOTICE
```

**不包含、且永远不应提交到公开仓库的内容：**

- `data/grammar.db`、`data/title_reocr.json`、版面坐标、词条、目录、术语映射及任何派生 OCR；
- `data/pages/` 下的扫描图、`source_books/` 下的 PDF；
- `build/`、`dist/`、`*.exe`、日志、浏览器缓存或个人路径。

这些路径已写入 [.gitignore](.gitignore)。发布前仍建议亲自执行敏感内容扫描（见下文）。

## 环境要求

- Python **3.12**（本机验证版本；其他较新的 3.x 未验证）。
- 建立完整索引：Windows / Linux / macOS 均可尝试，依赖 `requirements.txt`。GPU 加速仅在 Windows + DirectML 下验证。
- 桌面窗口与打包：Windows 10/11；WebView2 Runtime（Windows 11 通常自带）；依赖 `requirements-desktop.txt`。
- 前端不需要 Node.js、npm、CDN 或联网字体。

## 快速开始（自有数据）

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

本仓库不附带可直接检索的三书数据库。请在你有权处理的资料上完成索引（下一节）。服务读取的是 `data/grammar.db` 与 `data/pages/`；准备好后：

```powershell
python app.py
# 浏览器打开 http://127.0.0.1:8765/
```

或双击 `start_search.cmd` / 运行 `python launch.py`。启动脚本优先使用项目自己的 `.venv`，否则使用 PATH 中的 `python`，不依赖任何特定电脑的路径。

## 用自己的资料建索引

1. **放源文件**：把 PDF 放入 `source_books/`，或设置 `GRAMMAR_SRC_DIR` 指向你的目录。默认元数据在 [common.py](common.py) 的 `BOOKS` 中（标题、页数、源文件名、扫描宽度、印刷页偏移）。换书时请修改它和前端 `static/app.js` 的书籍展示信息。
2. **初始化并渲染页面**：

   ```powershell
   python indexer.py init
   python indexer.py render
   python indexer.py status
   ```

   `render` 从 PDF 内嵌扫描图生成站内 JPEG。本仓库的 `tools/normalize_guoyu_pages.py` 是针对某部负片扫描原著的幂等维护脚本；自己的书若也需要反相，请先确认扫描风格并修改其中的路径、页码范围与阈值，或直接跳过。

3. **OCR（可断点续跑）**：

   ```powershell
   python indexer.py ocr --workers 2 --retry-failed
   ```

   首次运行 RapidOCR 可能需要下载它自己的开源模型权重；模型缓存由 RapidOCR 管理，不在仓库中。CPU 可用但较慢。若要用 DirectML：

   ```powershell
   pip install --no-deps --target .runtime\dml onnxruntime-directml==1.24.4
   ```

   `ocr_engine.py` 会优先使用 `.runtime/dml`；设置 `GRAMMAR_OCR_DML=0` 可强制 CPU。若想用另一套 CPU ONNX Runtime，请不要把它与 DML 版本装进同一环境，建议像上面一样隔离安装。

4. **词条级索引（可选、需要适配）**：`tools/probe_bands.py`、`tools/reocr_titles.py`、`tools/extract_entries.py` 是从扫描版面提取「词条标题/释义/正文行」的参考工具。它们依赖按特定版式调好的阈值、标题坐标与中间 JSON，不是通用 PDF 解析器；换书或换版式通常需要重新调整。`normalize_guoyu_pages.py` 的 docstring 说明了其操作对象。

### 可选的本地语料配置（不随仓库分发）

以下文件放在本机 `data/`，用于让站内体验适配你手里的具体书籍；没有它们程序仍可启动，只是章节导航、概念映射、词条标题人工订正为空：

| 文件 | 作用 | 格式示例 |
|---|---|---|
| `data/guoyu_toc.json` | 章节型原著的目录 `[章号, 原文标题, 中文显示标题, 印刷起始页]` | [examples/guoyu_toc.example.json](examples/guoyu_toc.example.json) |
| `data/guoyu_back.json` | 附录/参考文献/索引 `[原文名, 中文名, 印刷页]` | [examples/guoyu_back.example.json](examples/guoyu_back.example.json) |
| `data/guoyu_terms.json` | `[中文查询别名[], 原著检索术语[], 章号或 -1]` | [examples/guoyu_terms.example.json](examples/guoyu_terms.example.json) |
| `data/title_overrides.json` | 个别标题 OCR 错读的本地人工订正 | [examples/title_overrides.example.json](examples/title_overrides.example.json) |

**请勿把真实书中目录、释义、例句、译文或大段 OCR 贴进公开 Issue、示例或提交。**

## 配置项

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `GRAMMAR_HOST` | `127.0.0.1` | 本地 HTTP 监听地址；不建议暴露到公网 |
| `GRAMMAR_PORT` | `8765` | 网页版端口；桌面版忽略并选择空闲端口 |
| `GRAMMAR_DATA_DIR` | `<repo>/data` | SQLite、页面图与缓存目录 |
| `GRAMMAR_SRC_DIR` | `<repo>/source_books` | 原始 PDF 目录 |
| `GRAMMAR_OCR_DML` | `1` | 有 DirectML 运行时则用 GPU，设为 `0` 强制 CPU |
| `GRAMMAR_ORT_DML_DIR` | `<repo>/.runtime/dml` | 隔离安装的 ONNX Runtime DirectML 目录 |
| `GRAMMAR_DESKTOP_HOME` | `%LOCALAPPDATA%\KoreanGrammarSearch` | 桌面版日志与 WebView 配置/最近搜索存储目录 |

## 打包为 Windows 桌面 exe

先完成索引，确保 `data/grammar.db` 与 `data/pages/` 存在，再安装桌面打包依赖：

```powershell
pip install -r requirements-desktop.txt
python packaging\build_desktop.py
```

- 输出：`build/dist/韩语语法检索器.exe`（单文件；大小主要由你自己的扫描图和数据库决定，源码仓库不包含成品）。
- `--install` 会把构建结果复制到当前用户桌面；`--skip-assets` 复用已有图标资源。
- 构建脚本先通过 SQLite backup API 生成一致的只读快照，再用 PyInstaller onefile + windowed + splash 打包。脚本内有针对本三书语料的完整性校验（3068 页）；复用到其他语料时请同步修改。
- 窗口默认 1320×900、允许最大化与缩放，最小 400×620；关闭窗口即退出进程并停止私有服务。启动画面为原创新绘，图标也是项目原创。
- `packaging/pyi_rth_pythonnet.py` 帮助冻结后的 pythonnet 找到 `Python.Runtime.dll` 与打包的 Python DLL；这是 Windows 单文件打包最容易出问题的环节之一，若升级 `pywebview`/`pythonnet`/`PyInstaller`，请在干净虚拟机重新做双击验收。
- 故障日志：`%LOCALAPPDATA%\KoreanGrammarSearch\logs\desktop.log`。桌面版最近搜索保存在同一目录的 WebView 配置档内，不写入安装目录。

## 工作方式与边界

- **搜索**：文本先做 NFKC、小写、去除标点空格；可选语法的括号展开为带/不带变体；条目检索优先整组词相邻、标题完整命中，再以释义和正文行辅助；原文页检索用于定位行段。
- **结果页**：顶部导航栏显示返回首页、当前查询框和紧凑品牌；结果显示为白底轻阴影卡片。桌面端词条与概念结果并排/分栏，手机单栏自适应。
- **查看器**：按原书图像坐标绘制命中区域，放大后滚动或拖动；查看器不会修改扫描图。桌面模式隐藏「原图新标签」外链。
- **准确性**：扫描小字、上下标、表格与多栏目录的 OCR 都可能有误；命中结果只是定位线索，请以原书画面为准。本项目不保证 OCR 逐字准确，也不把识别文字当作权威底稿。
- **隐私**：网页版只监听本机回环地址；前端只请求同源 `/api/*`、`/pages/*`、`/static/*`。桌面版随机回环端口只供内嵌 WebView 使用。没有账号系统、第三方统计或云同步。发布公开仓库前仍请自行检查提交内容，避免将私人路径、书名批注、缓存或密钥带入 Git 历史。

## 验证建议

```powershell
python -m compileall app.py common.py indexer.py ocr_engine.py desktop_app.py tools packaging
python -c "import app, common, indexer, ocr_engine, desktop_app; print('imports ok')"
git status --short --ignored
```

在没有真实语料的全新克隆中，可以启动服务做首页、键盘组件与 API 空数据响应测试；完整检索、打开扫描页和桌面成品验收必须由你在本地用合法资料完成。不要为测试把书页截图或数据库提交到仓库。

## 许可证

Copyright 2026 Nerula。

本项目原创代码与原创图形资源采用 **Apache License 2.0**，见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。第三方 Python 包、模型与系统组件归各自作者所有并遵循各自许可证；本仓库不包含它们的数据权重或书籍内容。
