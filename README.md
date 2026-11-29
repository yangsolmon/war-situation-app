# 전황 상황판 (phone app)

러시아·우크라이나 전황 요약 PWA. 내용은 비밀번호로 암호화되어 `docs/vault.json`에만 들어 있습니다.

- 실시간: DeepStateMap 통제선·회색지대·공격 방향 (10분마다 갱신), 국제 뉴스 생방송(YouTube)
- 정리 자료: `../ukraine-war-dashboard.html`의 검증 자료를 `tools/extract.py`가 가져옴
- 사진: `docs/img/sat` (Sentinel-2 cloudless 2024, EOX), `docs/img/wpn` (Wikimedia Commons, 각 사진의 작가·라이선스는 앱 안에 표시)

## 갱신
1. `python -I tools/serve_build.py` (port 8806) 실행
2. http://127.0.0.1:8806/build?auto=1 열기 → 저장된 데이터 키로 재암호화 (비밀번호 불필요)
3. 커밋·푸시

`tools/.datakey`는 이 PC에만 있어야 하며 커밋하지 않습니다(.gitignore).
