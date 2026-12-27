#!/usr/bin/env python3
"""JVM CHECK 미니앱 HTML(tracker-miniapp/index.html)을 GitHub Pages용 PWA index.html로 바꿉니다.

사용법:
    python3 pwa_patch.py <원본 index.html> [출력 index.html]

- <head>에 manifest·theme-color·아이콘·애플 메타·웹 폰트(CDN, 실패 시 fallback) 연결을 넣고
- 문서 제목을 앱 이름(JVM CHECK)으로 바꾸고
- 미니앱 전용 배경(_platform/backdrops/f6.jpg)을 그라데이션 배경으로 대체하고
- Pretendard(웹 폰트) 이름을 폰트 스택에 추가하고
- </body> 앞에 Service Worker 등록 + 상태바 theme-color 동기화 스크립트를 붙입니다.
이미 패치된 파일을 다시 넣어도 결과는 같습니다(멱등).
"""
import sys
import pathlib

TITLE_OLD = "<title>신규폰·매장 트래커</title>"

PWA_HEAD = """<title>JVM CHECK</title>
<!-- PWA: 홈 화면 앱(설치) 메타 -->
<meta name="description" content="신규폰 출시 일정 · 매장 정보 · 데일리 방문 트래커 JVM CHECK">
<link rel="manifest" href="./manifest.json">
<meta name="theme-color" id="pwaThemeColor" content="#F4F6FA">
<link rel="icon" type="image/png" sizes="192x192" href="./icons/icon-192.png">
<link rel="icon" type="image/png" sizes="512x512" href="./icons/icon-512.png">
<link rel="apple-touch-icon" sizes="180x180" href="./icons/icon-180.png">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="JVM CHECK">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<!-- PWA: 웹 폰트(외부 네트워크가 없으면 아래 CSS의 fallback 폰트로 표시) -->
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/galmuri@2.40.3/dist/galmuri.css">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap">
<style id="pwaStandalone">
  @media (display-mode: standalone) {
    .wrap { padding-top: calc(8px + env(safe-area-inset-top)); }
  }
</style>"""

HERO_OLD = "  background: var(--hero) url(_platform/backdrops/f6.jpg) center / cover;"
HERO_NEW = (
    "  /* PWA: 픽클 미니앱 전용 배경(_platform/...) 대신 그라데이션 배경 */\n"
    "  background: radial-gradient(120% 130% at 88% 0%, #2B4E7A 0%, rgba(43, 78, 122, 0) 55%), "
    "linear-gradient(135deg, #14181F 0%, #1A2331 55%, #123038 100%);"
)

FONT_PATCHES = [
    (
        "  font-family: Pretendard, system-ui, sans-serif;",
        "  font-family: 'Pretendard Variable', Pretendard, system-ui, sans-serif;",
    ),
    (
        "  --font-sans: 'Pretendard', system-ui, sans-serif;",
        "  --font-sans: 'Pretendard Variable', 'Pretendard', system-ui, sans-serif;",
    ),
    (
        "  --font-kr: 'Galmuri11', 'Pretendard', sans-serif;",
        "  --font-kr: 'Galmuri11', 'Pretendard Variable', 'Pretendard', sans-serif;",
    ),
]

NAVER_HELPER_OLD = "  function telHref(phone) {"
NAVER_HELPER_NEW = """  function naverMapUrl(q) {
    const enc = encodeURIComponent(q);
    const web = 'https://m.map.naver.com/search?query=' + enc;
    const ua = navigator.userAgent || '';
    if (/Android/i.test(ua)) {
      return 'intent://search?query=' + enc +
        '&appname=https%3A%2F%2Fbbidorisoo-create.github.io%2Fjvm-check%2F' +
        '#Intent;scheme=nmap;action=android.intent.action.VIEW;category=android.intent.category.BROWSABLE;package=com.nhn.android.nmap;' +
        'S.browser_fallback_url=' + encodeURIComponent(web) + ';end';
    }
    if (/iPhone|iPad|iPod/i.test(ua)) {
      return 'nmap://search?query=' + enc + '&appname=https%3A%2F%2Fbbidorisoo-create.github.io%2Fjvm-check%2F';
    }
    return 'https://map.naver.com/p/search/' + enc;
  }
  function naverLinkAttrs() {
    const ua = navigator.userAgent || '';
    return /Android|iPhone|iPad|iPod/i.test(ua) ? '' : ' target="_blank" rel="noopener"';
  }

  function telHref(phone) {"""

NAVER_LINE_OLD = "    const naver = 'https://m.map.naver.com/search?query=' + encodeURIComponent(q);"
NAVER_LINE_NEW = "    const naver = naverMapUrl(q);"
NAVER_A_OLD = """'<a class="btn ghost sm" href="' + esc(naver) + '" target="_blank" rel="noopener"><svg class="glyph" aria-hidden="true"><use href="#glyph-map-pin"></use></svg>네이버지도</a>'"""
NAVER_A_NEW = """'<a class="btn ghost sm" href="' + esc(naver) + '"' + naverLinkAttrs() + '><svg class="glyph" aria-hidden="true"><use href="#glyph-map-pin"></use></svg>네이버지도</a>'"""

END_OLD = "</script>\n</body>\n</html>"
PWA_TAIL = """</script>
<script>
/* PWA: Service Worker 등록(오프라인 캐시·빠른 로딩) + 상태바 theme-color 동기화 */
(function () {
  if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('./sw.js').catch(function () {});
    });
  }
  var meta = document.getElementById('pwaThemeColor');
  var dark = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  function syncThemeColor() {
    if (!meta) return;
    var arcade = document.documentElement.getAttribute('data-theme') === 'arcade';
    meta.setAttribute('content', arcade ? '#0D0E21' : (dark && dark.matches ? '#1B1F27' : '#F4F6FA'));
  }
  if (window.MutationObserver) {
    new MutationObserver(syncThemeColor).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  }
  if (dark) {
    if (dark.addEventListener) dark.addEventListener('change', syncThemeColor);
    else if (dark.addListener) dark.addListener(syncThemeColor);
  }
  syncThemeColor();
})();
</script>
</body>
</html>"""


def apply_once(html: str, label: str, old: str, new: str, marker: str) -> tuple[str, bool]:
    """marker가 이미 있으면 적용됨으로 보고 건너뜀. old가 없으면 오류."""
    if marker in html:
        print("이미 적용됨:", label)
        return html, True
    if old not in html:
        print("!! 기준 문구를 찾지 못했습니다 — 원본 형식이 바뀌었을 수 있습니다:", label)
        return html, False
    html = html.replace(old, new, 1)
    print("적용:", label)
    return html, True


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    src = pathlib.Path(sys.argv[1])
    dst = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else src
    html = src.read_text(encoding="utf-8")

    # 1) head: manifest·아이콘·폰트·PWA 메타 + 제목
    html, ok = apply_once(
        html,
        "head (manifest·theme-color·아이콘·웹 폰트)",
        TITLE_OLD,
        PWA_HEAD,
        '<link rel="manifest" href="./manifest.json">',
    )
    if not ok:
        return 2

    # 2) 히어로 배경: 미니앱 플랫폼 전용 이미지 → 그라데이션
    title_ok = True
    if "url(_platform/backdrops/f6.jpg)" in html:
        html = html.replace(HERO_OLD, HERO_NEW, 1)
        print("적용: 히어로 배경(_platform → 그라데이션)")
    else:
        print("이미 적용됨: 히어로 배경")

    # 3) 폰트 스택에 Pretendard Variable 추가
    for old, new in FONT_PATCHES:
        if new in html:
            print("이미 적용됨: 폰트 스택", old.strip()[:40])
            continue
        if old not in html:
            print("!! 기준 문구를 찾지 못했습니다 — 폰트 스택:", old.strip()[:40])
            title_ok = False
            continue
        html = html.replace(old, new, 1)
        print("적용: 폰트 스택", old.strip()[:40])
    if not title_ok:
        return 2

    # 4) 네이버지도 앱 직행(Android intent:// · iOS nmap:// · PC 웹)
    html, ok = apply_once(
        html,
        "helper (naverMapUrl / naverLinkAttrs)",
        NAVER_HELPER_OLD,
        NAVER_HELPER_NEW,
        "function naverMapUrl(q)",
    )
    if not ok:
        return 2
    if NAVER_LINE_OLD in html:
        cnt = html.count(NAVER_LINE_OLD)
        html = html.replace(NAVER_LINE_OLD, NAVER_LINE_NEW)
        print(f"적용: naver URL 직행 ({cnt}곳)")
    elif "const naver = naverMapUrl(q);" in html:
        print("이미 적용됨: naver URL 직행")
    if NAVER_A_OLD in html:
        cnt = html.count(NAVER_A_OLD)
        html = html.replace(NAVER_A_OLD, NAVER_A_NEW)
        print(f"적용: naver <a> target 분기 ({cnt}곳)")
    elif "naverLinkAttrs()" in html:
        print("이미 적용됨: naver <a> target 분기")

    # 5) 끝: Service Worker 등록 + theme-color 동기화
    html, ok = apply_once(
        html,
        "tail (Service Worker 등록·theme-color 동기화)",
        END_OLD,
        PWA_TAIL,
        "navigator.serviceWorker.register('./sw.js')",
    )
    if not ok:
        return 2

    dst.write_text(html, encoding="utf-8")
    print("저장:", dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
