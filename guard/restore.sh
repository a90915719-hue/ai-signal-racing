#!/bin/sh
# 경마 보드 서버단 자동 복원 — GitHub Actions(.github/workflows/guard-restore.yml)가 부릅니다.
#
# main 에 push 가 들어올 때마다 돌면서
#   1) index.html 이 정본(guard/index.canonical.html)과 같은지 보고 (guard/splice.py --check)
#   2) 다르면 정본 + 지금 파일의 '결과'만 합쳐 되돌리고 (--apply) 커밋·푸시합니다.
#   3) sw.js 의 CACHE_NAME 을 현재 시각(KST)으로 올려 폰 캐시가 옛 화면을 붙들지 않게 합니다.
#
# 무한 반복 방지: 되돌린 커밋은 메시지가 "guard:" 로 시작합니다. 그 커밋이 다시 트리거해도
#   워크플로 쪽(github-actions[bot])과 이 스크립트 쪽(메시지) 두 곳에서 건너뜁니다.
#
# 입력(환경변수): BRANCH(기본: GitHub 이 빌드하는 브랜치, 없으면 main) · MAX_TRY(기본 3)
set -eu

BRANCH="${BRANCH:-${GITHUB_REF_NAME:-main}}"
MAX_TRY="${MAX_TRY:-3}"

msg="$(git log -1 --pretty=%s 2>/dev/null || echo '')"
case "$msg" in
  guard:*)
    echo "이미 복원 커밋입니다 — 건너뜁니다: $msg"
    exit 0
    ;;
esac

if [ ! -f guard/index.canonical.html ]; then
  echo "::error::정본 guard/index.canonical.html 이 없습니다 — 되돌릴 기준이 없어 복원할 수 없습니다"
  exit 1
fi

# 정본이 우리 보드인지 확인합니다. 정본까지 옛 판으로 바뀌었다면 그걸로 되돌리면 안 되므로 멈춥니다.
# (우리 보드 표시: expertTags·bb-ai-desc — 옛 판에는 expertTags 가 없습니다. 표시 이름을 바꾸면 여기도 같이 고칩니다.)
if ! grep -q "expertTags" guard/index.canonical.html || ! grep -q "bb-ai-desc" guard/index.canonical.html; then
  echo "::error::정본이 우리 보드 형태가 아닙니다(expertTags·bb-ai-desc 없음) — 옛 판일 수 있어 복원하지 않았습니다. 정본을 확인하세요."
  exit 1
fi

git config user.name "guard-bot"
git config user.email "guard-bot@users.noreply.github.com"

attempt=1
while [ "$attempt" -le "$MAX_TRY" ]; do
  git fetch --quiet origin "$BRANCH"
  git reset --quiet --hard "origin/$BRANCH"

  set +e
  python3 guard/splice.py --check
  rc=$?
  set -e

  if [ "$rc" -eq 0 ]; then
    echo "정본과 같습니다 — 되돌릴 것 없음"
    exit 0
  fi
  if [ "$rc" -ne 1 ]; then
    echo "::error::가드 점검 실패 (exit $rc) — 정본을 읽지 못했습니다"
    exit 1
  fi

  cause="$(git log -1 --pretty='%h %s')"
  python3 guard/splice.py --apply

  python3 - <<'PY'
import datetime, pathlib, re, sys

path = pathlib.Path("sw.js")
with open(path, encoding="utf-8", newline="") as f:
    src = f.read()
now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)
name = "ai-signal-racing-" + now.strftime("%Y%m%d-%H%M")
out, n = re.subn(r"(const CACHE_NAME\s*=\s*')[^']*(')", r"\g<1>" + name + r"\g<2>", src, count=1)
if n == 0:
    sys.exit("sw.js 에서 CACHE_NAME 을 찾지 못했습니다")
with open(path, "w", encoding="utf-8", newline="") as f:
    f.write(out)
print("SW 캐시 이름:", name)
PY

  git add index.html sw.js
  if git diff --cached --quiet; then
    echo "바뀐 것이 없습니다 — 되돌릴 것 없음"
    exit 0
  fi

  git commit --quiet -m "guard: PC 덮어쓰기 자동 복원 — 정본(우리 4두·축마·이유태그·조합) 되살림 · 원인 ${cause}"
  echo "복원 커밋: $(git log -1 --pretty='%h %s')"

  if git push --quiet origin "HEAD:${BRANCH}"; then
    echo "복원 푸시 완료 — 원인 커밋 ${cause}"
    exit 0
  fi

  echo "푸시 거절 — 최신 상태를 다시 받아 재시도합니다 (${attempt}/${MAX_TRY})"
  sleep 5
  attempt=$((attempt + 1))
done

echo "::error::${MAX_TRY}번 시도에도 푸시하지 못했습니다"
exit 1
