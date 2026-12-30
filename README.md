# JVM CHECK (PWA)

신규폰 출시 일정 · 매장 정보 · 데일리 방문 트래커 **JVM CHECK**를 휴대폰 홈 화면 아이콘으로 바로 열 수 있게 만든 웹 앱(PWA)입니다.

- 주소: https://bbidorisoo-create.github.io/jvm-check/
- GitHub: https://github.com/bbidorisoo-create/jvm-check
- 안드로이드 크롬: 주소를 연 뒤 우측 상단 ⋮ → **앱 설치**(또는 **홈 화면에 추가**)
- 아이폰 사파리: 공유 → **홈 화면에 추가**

## 구성

| 파일 | 설명 |
| --- | --- |
| `index.html` | 실제 배포 화면(픽클 미니앱 `tracker-miniapp/index.html`에 PWA 연결부를 붙인 것) |
| `tracker-source.html` | 패치 전 원본 미니앱 HTML 사본(재생성용) |
| `manifest.json` | 앱 이름·아이콘·테마색 등 설치 정보 |
| `sw.js` | Service Worker. 네트워크 우선 → 열 때마다 최신 `index.html`을 받아오고, 인터넷이 없으면 마지막으로 받아둔 화면을 보여줌. 외부 주소(네이버지도·카카오맵·전화 `tel:`·폰트 CDN·기사 링크)는 가로채지 않음 |
| `icons/icon-192.png`, `icons/icon-512.png`, `icons/icon-180.png`, `icons/icon-512-maskable.png` | 홈 화면·파비콘 아이콘 |
| `icon-source.png` | 아이콘 원본 이미지(1024×1024, 블루·민트 `J` 모노그램 + 체크 배지) |
| `make_icons.py` | 아이콘 생성 스크립트(Pillow + OpenCV). `icon-source.png` → `icons/*.png` |
| `pwa_patch.py` | 원본 미니앱 HTML에 manifest·아이콘·웹 폰트·Service Worker 연결부를 붙이는 스크립트 |

## 갱신 방법

1. 최신 미니앱 원본(`tracker-miniapp/index.html`)을 이 폴더의 `tracker-source.html`로 덮어씁니다.
   (화면의 데이터는 파일 안 `const DATA = {...};` 한 줄에 들어 있고, `pwa_patch.py`는 이 줄을 건드리지 않습니다.)
2. PWA 연결부를 다시 붙입니다. (이미 붙은 파일에 또 실행해도 결과는 같습니다)

   ```bash
   python3 pwa_patch.py tracker-source.html index.html
   ```

3. `sw.js`의 캐시 이름(`jvm-check-v1`)을 올리고 `main` 브랜치에 push합니다.
4. GitHub Pages가 1분 안팎으로 다시 배포되고, 앱을 열면 새 화면이 표시됩니다.
   (Service Worker가 네트워크 우선이라 별도 캐시 삭제가 필요 없습니다.)

## 참고

- 이 페이지는 정적 호스팅(GitHub Pages)에 올라간 독립 웹 앱입니다. 저장값(`localStorage`)은 도메인별로 따로 저장되므로, 픽클 앱 안의 `JVM CHECK` 미니앱에 저장해 둔 체크·메모·테마 값과는 자동으로 공유되지 않습니다. 대신 **매장 정보 탭 맨 위의 `백업 내보내기` / `백업 불러오기`** 버튼으로 JSON 파일(`jvm-check-backup-YYYY-MM-DD.json`)에 담아 웹 ↔ 피클 미니앱, 휴대폰 ↔ PC 사이에서 옮길 수 있습니다. 불러오기는 같은 날짜·매장 항목만 백업 값으로 바꾸고 백업에 없는 기존 기록은 그대로 둡니다.
- 저장소는 공개(public)입니다. 주소를 아는 사람은 누구나 화면을 볼 수 있습니다. (체크·메모는 보는 사람의 기기에만 저장됩니다)
- 웹 폰트(Pretendard Variable·Galmuri11·Press Start 2P)는 CDN에서 불러오고, 네트워크가 없으면 시스템 폰트로 대체 표시됩니다.
- 저장해 둔 값은 `localStorage` 키마다 따로 저장됩니다. 브라우저 데이터를 지우면 함께 지워집니다.
