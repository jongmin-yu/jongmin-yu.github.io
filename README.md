# Academic Homepage

GitHub Pages로 배포하는 한/영 병행 학술 홈페이지

## 구성

- `index.html`, `style.css`, `script.js`: 사이트 본체
- `data/profile.json`: 이름·소개·주 연구주제·학력·경력·대외활동·연구용역·수상 (국문/영문)
- `data/publications_manual.json`: CV의 논문 목록, APA 형식 (`*기울임*` 표기, 논문 추가·수정은 여기서)
- `data/publications.json`: 화면에 표시되는 실적 (자동 생성, 직접 수정 불필요)
- `scripts/update_publications.py`: Scholar 피인용 수 수집 스크립트
- `scripts/build_cv.py`: 국문·영문 CV PDF 생성 스크립트 (`cv/` 폴더)
- `cv/photo_ko.jpg`: CV 사진 (영문 CV용 사진을 따로 쓰려면 `cv/photo_en.jpg` 추가)
- `.github/workflows/update-publications.yml`: 매주 월요일, 그리고 데이터 파일이 바뀔 때마다 자동 실행

## 배포

1. GitHub에서 `<username>.github.io` 이름의 공개 저장소 생성
2. 이 폴더의 모든 파일 업로드 (`.github` 폴더 포함)
3. Settings → Pages → Source: `Deploy from a branch`, Branch: `main` / `(root)`
4. 몇 분 후 `https://<username>.github.io` 접속

## 자동 갱신

- Actions 탭 → `Update publications and CV` → `Run workflow`로 즉시 실행 가능
- Google Scholar는 GitHub 서버 IP를 차단할 수 있음
- 차단 시 `profile.json`의 `orcid`를 입력하면 OpenAlex로 대체 수집
- 논문 목록은 `publications_manual.json`이 기준이며, Scholar에서는 피인용 수·링크·지표만 덧붙임
- Scholar에만 있는 논문은 자동 추가하지 않음 (`APPEND_UNMATCHED = True`로 바꾸면 추가)
- `profile.json`·`publications_manual.json`을 고치면 CV PDF가 자동으로 다시 만들어짐

## 로컬 미리보기

```
python3 -m http.server 8000
```

`http://localhost:8000` 접속 (`file://`로 열면 JSON을 읽지 못함)
