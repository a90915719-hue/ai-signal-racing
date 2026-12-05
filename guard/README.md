# 🛡️ 경마 보드 덮어쓰기 가드

이 폴더는 `index.html`이 통째로 옛 버전으로 덮어써지는 사고를 막기 위한 장치입니다.

## 무슨 일이 있었나 (2026-12-05)

- 12:18 커밋 `c2e2442`("Auto update 20261205 results (1 races)")는 **결과만 바뀐 커밋이 아닙니다.**
  `index.html` 전체를 **11:04 커밋 `97495b0` 상태로 되돌린 뒤** 결과만 새로 얹었습니다.
  그래서 11:43~12:13에 올린 우리 4두 실전 압축형(축마·이유태그·조합·`bb-ai-desc` 표시)이 전부 사라졌습니다.
- 그 커밋은 GitHub Actions가 아니라 **PC에서 도는 로컬 자동화**(1호기 쪽)가 만든 것입니다.
  저장소에 워크플로우 파일이 없고, 커밋 2초 뒤 `sw.js`까지 함께 올리는 패턴이 계속 반복됩니다.

## 가드의 규칙

1. **정본은 `guard/index.canonical.html` 하나**입니다. 우리 4두·축마·이유태그·조합·화면 코드가 모두 여기에 있습니다.
2. 결과 자동 업데이트가 들어오면 **`results` 블록만** 정본에 합칩니다. 나머지 필드는 정본이 이깁니다.
3. 새로 마번을 편성했을 때만 정본을 갱신합니다: `python3 guard/splice.py --lock`

## 쓰는 법

```sh
python3 guard/splice.py --check    # 0=정상, 1=덮어쓰기 감지, 2=오류
python3 guard/splice.py --apply    # index.html을 '정본 + 최신 결과'로 복구
python3 guard/splice.py --lock     # 지금 index.html을 새 정본으로 저장 (편성 직후에만)
```

## 1호기

`a90915719-hue/ai-signal-racing` 저장소는 **김비서 전담**입니다.
1호기는 이 저장소의 `index.html`을 만들거나 고치거나 올리지 않습니다.

## 서버 쪽 자동 복원 (2026-12-05 신설)

`.github/workflows/guard-restore.yml` — `main` 에 push 가 들어오면 GitHub 서버가 곧바로 `guard/restore.sh` 를 돌립니다.
정본과 다르면 **`splice.py --apply` 로 되돌려 커밋**하고(메시지가 `guard:` 로 시작), `sw.js` 캐시 이름도 현재 시각으로 올립니다.
PC 자동화가 몇 번을 덮어써도 서버에서 바로 되돌아옵니다.
(1차 방어 = 이 워크플로 · 2차 방어 = 5분마다 도는 `경마 보드 덮어쓰기 자동복구` 액션)
