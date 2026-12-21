# 한국어 문법 검색기 · Korean Grammar Searcher

[简体中文](README.md) · [English](README.en.md) · **한국어**

## 제품 소개

**Korean Grammar Searcher(한국어 문법 검색기)**는 한국어 문법을 학습하고 연구하는 사용자를 위한 오프라인 로컬 문법 검색 및 원문 대조 읽기 도구입니다. 사용자가 적법하게 보유한 스캔본 한국어 문법서를 비공개로 검색할 수 있는 로컬 지식 베이스로 바꾸어 줍니다. 한국어 문법 형태나 중국어 개념어를 입력하면 책별로 관련 표제어나 논의 부분을 확인할 수 있고, 해당 원서 스캔 페이지로 바로 이동해 반투명 강조 상자로 일치 위치를 대조할 수 있습니다. 로컬 브라우저에서 실행하거나 네이티브 창을 갖춘 Windows 데스크톱 앱으로 패키징할 수 있으며, 깔끔한 흰색 사전 스타일 UI, 독립된 검색 결과 화면, 최근 검색, 화상 한글 키보드, 확대·드래그·페이지 이동을 지원하는 원문 뷰어를 제공합니다.

> **이 저장소에는 비식별화된 소스 코드만 포함되어 있습니다.** 문법서 PDF, 스캔 이미지, OCR 텍스트, 표제어 데이터, 번역된 목차, 검색 데이터베이스, 모델 가중치, 패키징된 실행 파일은 포함되거나 배포되지 않습니다. 전체 검색 기능을 이용하려면 사용자가 적법하게 확보한 자료를 직접 준비하고 로컬에서 색인을 구축해야 합니다.

---

![깔끔한 흰색 사전 스타일 홈 화면: 이름, 검색창, 화상 한글 키보드, 최근 검색만 표시](docs/preview.png)

## 버전

- 현재 버전: **v1.0.0** (2026-12-21), 첫 공개 소스 코드 릴리스 기준선입니다.
- 버전 번호는 저장소 루트의 [VERSION](VERSION) 파일을 기준으로 하며, 변경 이력은 [CHANGELOG.md](CHANGELOG.md)에서 확인할 수 있습니다.
- 버전 업데이트에는 시맨틱 버저닝과 주석이 달린 Git 태그(예: `v1.0.0`)를 사용합니다. 각 릴리스에서는 `VERSION`, `CHANGELOG.md`, 커밋 메시지, GitHub Release를 함께 갱신합니다.

## 주요 기능

- **깔끔한 흰색 사전 스타일 인터페이스**: 홈 화면에는 이름, 검색창, 화상 한글 키보드, 최근 검색만 남았습니다. 검색을 제출하면 홈 화면 아래에 결과를 펼치지 않고 독립된 결과 페이지로 이동합니다.
- **진정한 두 페이지 상호작용**: 결과 페이지에는 **홈으로 돌아가기**, 상단 검색창, **수정**이 있습니다. 홈으로 돌아가면 최근 검색을 볼 수 있고, 항목을 클릭하면 다시 검색됩니다. 새로고침해도 검색어, 필터, 최근 검색 기록이 복원됩니다.
- **화상 한글 키보드**: 표준 두벌식 배열을 순수 프런트엔드로 구현해 받침의 자동 조합과 분리를 지원합니다. `Shift`로 쌍자음과 복합 모음을 입력하며, 백스페이스·지우기·검색·키보드 접기를 지원합니다. 한국어 입력기가 설치되어 있지 않아도 단어를 직접 조합할 수 있습니다.
- **세 책 대조 검색**: 두 권의 표제어 중심 문법서는 문법 항목별 표제어 카드로 찾아 주고, 장별로 논술하는 세 번째 학술서는 원문 단락과 장으로 위치를 찾아 줍니다. 결과는 책별로 나뉘며 개별 필터링이 가능합니다.
- **원문이 유일한 근거**: 표제어나 단락을 열면 원서 스캔 페이지가 로드되며 확대, 드래그, 페이지 이동을 지원합니다. 일치 위치는 반투명 파란 상자로 표시됩니다. OCR은 검색 위치를 돕는 역할만 하며 원문을 대신하지 않습니다.
- **중국어 개념 → 한국어 용어**: 장 중심 원서는 사용자가 설정한 ‘중국어 개념 → 한국어 검색어’ 매핑을 지원합니다. 설정이 없으면 자동으로 일반 전체 텍스트 검색으로 대체됩니다.
- **오프라인 데스크톱 에디션**: 단일 실행 파일에 필요한 페이지, 이미지, 데이터베이스가 내장됩니다. 시작 시 `127.0.0.1`의 임의의 빈 포트에서만 비공개 HTTP 서비스를 열고 시스템 Edge WebView2로 표시합니다. 외부 브라우저, 콘솔 창, 원격 측정이 없습니다.

## 저장소 구성

```text
.
├── app.py                    # 표준 라이브러리 HTTP 서버, 검색 및 API
├── common.py                 # 경로, 도서 메타데이터, SQLite 스키마/정규화
├── launch.py                 # 로컬 웹 실행기
├── indexer.py                # PDF → 페이지 JPEG, OCR → SQLite
├── ocr_engine.py             # 중국어·한국어 이중 모델 OCR 및 줄 단위 융합
├── desktop_app.py            # Windows 네이티브 창 + 내장 비공개 서비스
├── static/                   # 바닐라 HTML / CSS / JS, 프런트엔드 빌드 단계 없음
├── VERSION                   # 현재 버전 번호(단일 기준)
├── CHANGELOG.md              # 버전 업데이트 기록
├── README.en.md              # 영문 README
├── README.ko.md              # 한국어 README
├── tools/                    # 레이아웃 탐지, 제목 재인식, 표제어 추출 등 실험 스크립트
├── packaging/                # 아이콘/시작 화면 생성, PyInstaller 빌드 및 런타임 훅
├── assets/                   # 프로젝트 독자 제작 아이콘과 시작 화면
├── examples/                 # 선택적 코퍼스 설정 형식 예시(자리표시자 텍스트이며 책 데이터가 아님)
├── requirements.txt          # 전체 색인/OCR 환경
├── requirements-desktop.txt  # 데스크톱 창 및 패키징 의존성
├── LICENSE                   # Apache License 2.0
└── NOTICE
```

**포함되지 않으며 공개 저장소에 절대 커밋하면 안 되는 항목:**

- `data/grammar.db`, `data/title_reocr.json`, 레이아웃 좌표, 표제어, 목차, 용어 매핑 및 모든 파생 OCR
- `data/pages/` 아래의 스캔 이미지, `source_books/` 아래의 PDF
- `build/`, `dist/`, `*.exe`, 로그, 브라우저 캐시 또는 개인 경로

이 경로들은 이미 [.gitignore](.gitignore)에 포함되어 있습니다. 게시하기 전에 민감한 내용이 없는지 직접 검사하는 것도 권장합니다(아래 참고).

## 환경 요구 사항

- Python **3.12**(로컬에서 검증한 버전이며 다른 최신 3.x 버전은 검증하지 않았습니다).
- 전체 색인 구축: Windows / Linux / macOS에서 시도할 수 있으며 `requirements.txt`가 필요합니다. GPU 가속은 Windows + DirectML 환경에서만 검증했습니다.
- 데스크톱 창 및 패키징: Windows 10/11, WebView2 Runtime(Windows 11에는 보통 기본 포함), `requirements-desktop.txt`가 필요합니다.
- 프런트엔드에는 Node.js, npm, CDN 또는 웹 폰트가 필요 없습니다.

## 빠른 시작(직접 보유한 자료 사용)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

이 저장소에는 바로 검색할 수 있는 세 책 데이터베이스가 포함되어 있지 않습니다. 사용 권한이 있는 자료로 색인을 구축하세요(다음 절). 서비스는 `data/grammar.db`와 `data/pages/`를 읽습니다. 준비가 끝나면 다음과 같이 실행합니다.

```powershell
python app.py
# 브라우저에서 http://127.0.0.1:8765/ 열기
```

또는 `start_search.cmd`를 더블클릭하거나 `python launch.py`를 실행합니다. 실행 스크립트는 프로젝트 자체의 `.venv`를 우선 사용하고, 없으면 PATH의 `python`을 사용하므로 특정 컴퓨터의 경로에 의존하지 않습니다.

## 직접 보유한 자료로 색인 구축

1. **원본 파일 배치**: PDF를 `source_books/`에 넣거나 `GRAMMAR_SRC_DIR`을 자신의 디렉터리로 지정합니다. 기본 메타데이터는 [common.py](common.py)의 `BOOKS`에 있습니다(제목, 페이지 수, 원본 파일명, 스캔 너비, 인쇄 페이지 오프셋). 다른 책을 쓸 때는 이 값과 프런트엔드 `static/app.js`의 도서 표시 정보를 수정하세요.
2. **초기화 및 페이지 렌더링**:

   ```powershell
   python indexer.py init
   python indexer.py render
   python indexer.py status
   ```

   `render`는 PDF에 포함된 스캔 이미지로 사이트용 JPEG를 생성합니다. 이 저장소의 `tools/normalize_guoyu_pages.py`는 특정 네거티브 스캔 원서를 위한 멱등 유지보수 스크립트입니다. 직접 가진 책에도 반전이 필요하다면 먼저 스캔 방식을 확인한 뒤 그 안의 경로, 페이지 범위, 임계값을 수정하거나 그냥 건너뛰세요.

3. **OCR(중단 지점부터 재개 가능)**:

   ```powershell
   python indexer.py ocr --workers 2 --retry-failed
   ```

   RapidOCR을 처음 실행하면 자체 오픈소스 모델 가중치를 내려받아야 할 수 있습니다. 모델 캐시는 RapidOCR이 관리하며 저장소에는 들어 있지 않습니다. CPU에서도 동작하지만 느립니다. DirectML을 사용하려면:

   ```powershell
   pip install --no-deps --target .runtime\dml onnxruntime-directml==1.24.4
   ```

   `ocr_engine.py`는 `.runtime/dml`을 우선 사용하며, `GRAMMAR_OCR_DML=0`으로 CPU를 강제할 수 있습니다. 다른 CPU용 ONNX Runtime을 사용하려면 DML 버전과 같은 환경에 설치하지 말고 위처럼 격리해서 설치하세요.

4. **표제어 수준 색인(선택 사항, 별도 조정 필요)**: `tools/probe_bands.py`, `tools/reocr_titles.py`, `tools/extract_entries.py`는 스캔 레이아웃에서 표제어 제목·뜻풀이·본문 줄을 추출하기 위한 참고 도구입니다. 특정 판형에 맞춘 임계값, 제목 좌표, 중간 JSON에 의존하므로 범용 PDF 파서가 아닙니다. 다른 책이나 다른 판형에서는 보통 다시 조정해야 합니다. `normalize_guoyu_pages.py`의 docstring에 이 스크립트가 다루는 대상이 설명되어 있습니다.

### 선택적 로컬 코퍼스 설정(저장소에 배포되지 않음)

다음 파일을 로컬 `data/` 디렉터리에 두면 사이트 경험을 직접 가진 구체적인 책에 맞출 수 있습니다. 파일이 없어도 프로그램은 시작되지만 장 탐색, 개념 매핑, 표제어 제목 수동 교정은 빈 상태가 됩니다.

| 파일 | 역할 | 형식 예시 |
|---|---|---|
| `data/guoyu_toc.json` | 장 중심 원서의 목차 `[장 번호, 원문 제목, 중국어 표시 제목, 인쇄 시작 페이지]` | [examples/guoyu_toc.example.json](examples/guoyu_toc.example.json) |
| `data/guoyu_back.json` | 부록/참고문헌/색인 `[원문 이름, 중국어 이름, 인쇄 페이지]` | [examples/guoyu_back.example.json](examples/guoyu_back.example.json) |
| `data/guoyu_terms.json` | `[중국어 검색 별칭[], 원서 검색 용어[], 장 번호 또는 -1]` | [examples/guoyu_terms.example.json](examples/guoyu_terms.example.json) |
| `data/title_overrides.json` | 일부 제목의 OCR 오인식을 위한 로컬 수동 교정 | [examples/title_overrides.example.json](examples/title_overrides.example.json) |

**실제 책의 목차, 뜻풀이, 예문, 번역 또는 대량의 OCR 본문을 공개 Issue, 예시, 커밋에 붙여 넣지 마세요.**

## 설정 항목

| 환경 변수 | 기본값 | 설명 |
|---|---|---|
| `GRAMMAR_HOST` | `127.0.0.1` | 로컬 HTTP 바인딩 주소이며 공용 인터넷에 노출하지 않는 것이 좋습니다 |
| `GRAMMAR_PORT` | `8765` | 웹 버전 포트이며 데스크톱 버전은 무시하고 빈 포트를 선택합니다 |
| `GRAMMAR_DATA_DIR` | `<repo>/data` | SQLite, 페이지 이미지 및 캐시 디렉터리 |
| `GRAMMAR_SRC_DIR` | `<repo>/source_books` | 원본 PDF 디렉터리 |
| `GRAMMAR_OCR_DML` | `1` | DirectML 런타임이 있으면 GPU 사용, `0`이면 CPU 강제 |
| `GRAMMAR_ORT_DML_DIR` | `<repo>/.runtime/dml` | 격리 설치한 ONNX Runtime DirectML 디렉터리 |
| `GRAMMAR_DESKTOP_HOME` | `%LOCALAPPDATA%\KoreanGrammarSearch` | 데스크톱 로그 및 WebView 설정/최근 검색 저장 디렉터리 |

## Windows 데스크톱 실행 파일로 패키징

먼저 색인을 완료해 `data/grammar.db`와 `data/pages/`가 존재하도록 한 뒤 데스크톱 패키징 의존성을 설치합니다.

```powershell
pip install -r requirements-desktop.txt
python packaging\build_desktop.py
```

- 출력물: `build/dist/韩语语法检索器.exe`(단일 파일이며 크기는 주로 사용자의 스캔 이미지와 데이터베이스에 따라 결정됩니다. 소스 저장소에는 완성품이 없습니다).
- `--install`은 빌드 결과를 현재 사용자의 바탕 화면으로 복사하고, `--skip-assets`는 기존 아이콘 리소스를 재사용합니다.
- 빌드 스크립트는 먼저 SQLite backup API로 일관된 읽기 전용 스냅샷을 만든 뒤 PyInstaller onefile + windowed + splash로 패키징합니다. 스크립트에는 이 세 책 코퍼스(3068쪽)를 위한 무결성 검사가 들어 있으므로 다른 코퍼스에 재사용할 때는 함께 수정하세요.
- 창은 기본 1320×900이며 최대화와 크기 조절을 허용하고 최소 400×620입니다. 창을 닫으면 프로세스가 종료되고 비공개 서비스도 중지됩니다. 시작 화면과 아이콘은 모두 프로젝트에서 새로 그린 창작물입니다.
- `packaging/pyi_rth_pythonnet.py`는 동결된 pythonnet이 `Python.Runtime.dll`과 번들 Python DLL을 찾도록 돕습니다. Windows 단일 파일 패키징에서 가장 문제가 생기기 쉬운 부분 중 하나이므로 `pywebview`/`pythonnet`/`PyInstaller`를 업그레이드한 뒤에는 깨끗한 가상 머신에서 더블클릭 실행 검수를 다시 하세요.
- 문제 진단 로그: `%LOCALAPPDATA%\KoreanGrammarSearch\logs\desktop.log`. 데스크톱 버전의 최근 검색은 같은 디렉터리의 WebView 프로필에 저장되며 설치 디렉터리에는 기록되지 않습니다.

## 작동 방식과 한계

- **검색**: 텍스트는 먼저 NFKC 정규화, 소문자화, 문장 부호와 공백 제거를 거칩니다. 선택적 문법을 나타내는 괄호는 포함/미포함 변형으로 확장됩니다. 표제어 검색은 먼저 붙어 있는 전체 구와 제목 완전 일치를 우선하고, 뜻풀이와 본문 줄을 보조로 사용합니다. 원문 페이지 검색은 줄과 단락의 위치를 찾습니다.
- **결과 페이지**: 상단 탐색 바에는 홈으로 돌아가기, 현재 검색어 입력창, 간결한 브랜드 표시가 있습니다. 결과는 흰 바탕의 옅은 그림자 카드로 표시됩니다. 데스크톱에서는 표제어와 개념 결과가 나란히 또는 단으로 배치되고, 모바일에서는 단일 열로 자동 적응합니다.
- **뷰어**: 원서 이미지 좌표에 맞추어 일치 영역을 그리며, 확대 후 스크롤하거나 드래그할 수 있습니다. 뷰어는 스캔 이미지를 수정하지 않습니다. 데스크톱 모드에서는 ‘새 탭에서 원본 이미지 열기’ 외부 링크를 숨깁니다.
- **정확성**: 작은 글씨, 위첨자/아래첨자, 표, 여러 단으로 된 목차의 OCR은 오류가 있을 수 있습니다. 검색 결과는 위치를 찾기 위한 단서일 뿐이며 원서 화면을 기준으로 확인하세요. 이 프로젝트는 OCR의 축자적 정확성을 보장하지 않으며 인식된 텍스트를 권위 있는 원고로 간주하지 않습니다.
- **개인정보 보호**: 웹 버전은 로컬 루프백 주소에서만 수신하며, 프런트엔드는 같은 출처의 `/api/*`, `/pages/*`, `/static/*`만 요청합니다. 데스크톱 버전의 임의 루프백 포트는 내장 WebView만 사용합니다. 계정 시스템, 외부 통계, 클라우드 동기화는 없습니다. 공개 저장소에 게시하기 전에도 개인 경로, 책 주석, 캐시, 키가 Git 기록에 들어가지 않도록 직접 확인하세요.

## 검증 권장 사항

```powershell
python -m compileall app.py common.py indexer.py ocr_engine.py desktop_app.py tools packaging
python -c "import app, common, indexer, ocr_engine, desktop_app; print('imports ok')"
git status --short --ignored
```

실제 코퍼스가 없는 새 클론에서는 서비스를 시작해 홈 화면, 키보드 컴포넌트, 빈 데이터 API 응답을 테스트할 수 있습니다. 전체 검색, 스캔 페이지 열기, 데스크톱 완성품 검수는 적법하게 보유한 자료로 로컬에서 직접 수행해야 합니다. 테스트를 위해 책 페이지 스크린샷이나 데이터베이스를 저장소에 커밋하지 마세요.

## 라이선스

Copyright 2026 Nerula.

이 프로젝트의 독자 코드와 독자 그래픽 리소스는 **Apache License 2.0**을 따르며 [LICENSE](LICENSE)와 [NOTICE](NOTICE)를 참고하세요. 제3자 Python 패키지, 모델, 시스템 컴포넌트는 각 권리자의 소유이며 해당 라이선스를 따릅니다. 이 저장소에는 그들의 데이터 가중치나 서적 내용이 포함되지 않습니다.
