# 증시 버블 판독기

코스피·코스닥·미국 증시의 과열 정도를 0~100점으로 채점하는 웹앱입니다. 참고용이며 검증된 모형이 아닙니다.

- `site/index.html`: 화면. 직접 입력한 값은 각자의 브라우저에만 저장됩니다.
- `site/data.json`: 자동 수집값(FRED, FINRA).
- `collect.py`: 수집 스크립트. `python3 collect.py site/data.json`
- `.github/workflows/daily.yml`: 매일 08:12(한국시간) 수집하고 GitHub Pages에 배포합니다.

처음 한 번은 Settings > Pages > Source를 **GitHub Actions**로 바꿔야 합니다.
