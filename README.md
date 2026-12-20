# 종합자산투자 시뮬레이터 — GitHub 무료 웹 배포 & 매일 자동 업데이트 가이드

이 폴더(`github-deploy`)의 파일들을 GitHub에 올리면, **무료 웹 링크**가 생성되고 **매일 평일 오전 7시 30분(미국 장 마감 직후)**에 최신 경제지표가 자동으로 업데이트됩니다.  
공유받는 분은 회원가입이나 설치 없이 **링크 클릭 한 번**으로 PC·모바일 어디서든 사용할 수 있습니다.

---

## 5분 설정 방법

### 1단계: GitHub 가입 및 저장소 만들기
1. [github.com](https://github.com)에 접속해 무료 계정을 만듭니다.
2. 로그인 후 우측 상단 **`+` → `New repository`** 클릭
3. 설정 입력:
   - **Repository name**: 예) `macro-simulator` (영문·숫자·하이픈)
   - **Public** 선택 *(무료 GitHub Pages·Actions 사용 조건)*
   - 하단 **`Create repository`** 클릭

### 2단계: 파일 업로드
1. 생성된 저장소 화면에서 **`uploading an existing file`** 클릭
2. `github-deploy` 폴더 안에 있는 아래 항목들을 모두 끌어다 놓습니다:
   - `index.html`
   - `update_indicators.py`
   - `README.md`
   - `.github` 폴더 *(숨김 폴더가 안 보이면 탐색기 상단 `보기 → 표시 → 숨긴 항목` 체크)*
3. 하단 **`Commit changes`** 클릭

### 3단계: 웹 사이트(GitHub Pages) 켜기
1. 저장소 상단 **`Settings`** 탭 → 좌측 메뉴 **`Pages`** 클릭
2. **Build and deployment → Branch**에서 `main` 선택, 폴더는 `/ (root)` 그대로 두고 **`Save`** 클릭
3. 1~2분 뒤 상단에 아래 형태의 공유 링크가 나타납니다:
   ```
   https://<본인아이디>.github.io/macro-simulator/
   ```
   이 링크를 카카오톡·문자로 지인에게 공유하시면 됩니다!

### 4단계: 매일 자동 업데이트 권한 확인 (1회)
1. 저장소 상단 **`Settings`** → 좌측 **`Actions` → `General`** 클릭
2. 아래쪽 **Workflow permissions**에서 **`Read and write permissions`** 선택 후 **`Save`** 클릭
3. 저장소 상단 **`Actions`** 탭 → **`Update Macro Indicators Daily`** → **`Run workflow`** 버튼을 눌러 한 번 테스트하면 즉시 최신 지표로 갱신됩니다!

---

## 참고 사항
- 자동 수집 대상(13개): 미국 10년/2년물 국채금리, 장단기 금리차, 10년 BEI, WTI 유가, 국제 금, 구리, VIX, 달러 인덱스(DXY), 원/달러·엔/달러·브라질 헤알 환율, 스테이블코인 시총.
- 사용자가 입력하는 **보유자산 금액과 체크리스트**는 각 사용자의 브라우저(`localStorage`)에만 저장되므로, 여러 사람이 같은 링크를 써도 서로의 자산 정보는 절대 노출되지 않습니다.
