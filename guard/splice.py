#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""경마 보드 덮어쓰기 가드 (ai-signal-racing).

정본(guard/index.canonical.html) = 김비서가 확정한 보드.
지금 저장소의 index.html에서 **경주 결과(results)만** 받아 정본에 합칩니다.
그래서 결과 자동 업데이트가 들어와도 우리 4두·축마·이유태그·조합은 절대 바뀌지 않습니다.

사용법
  python3 guard/splice.py --check [--target PATH]
      0 = 정상(정본과 같음) · 1 = 덮어쓰기 감지(복구 필요) · 2 = 오류
  python3 guard/splice.py --apply [--target PATH]
      index.html 을 '정본 + 최신 결과'로 되돌립니다. (파일만 고침, 커밋은 따로)
  python3 guard/splice.py --lock [--target PATH]
      지금 index.html을 새 정본으로 저장합니다. (김비서가 새로 편성했을 때만)
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CANON = os.path.join(HERE, "index.canonical.html")
FIELDS = ["status", "r1", "r2", "r3", "p1", "p2", "p3", "quin", "trio", "tri"]


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _match_brace(text, open_idx):
    depth = 0
    for i in range(open_idx, len(text)):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
    raise ValueError("unbalanced braces")


def race_blocks(text):
    """{'서울_4': (results_open_idx, results_close_idx, results_dict)} 를 돌려준다."""
    out = {}
    pos = 0
    while True:
        i = text.find('"id": "', pos)
        if i < 0:
            break
        q = text.index('"', i + 7)
        race_id = text[i + 7:q]
        j = text.find('"results": {', q)
        if j < 0:
            break
        # 다음 경주의 id 앞이면 이 경주에 results가 없다는 뜻
        nxt = text.find('"id": "', q)
        if 0 <= nxt < j:
            pos = nxt
            continue
        o = text.index("{", j)
        c = _match_brace(text, o)
        try:
            data = json.loads(text[o:c + 1])
        except Exception:
            data = {}
        out[race_id] = (o, c, data)
        pos = c + 1
    return out


def render_results(d, nl="\r\n"):
    lines = ['{']
    items = [(k, d.get(k, "")) for k in FIELDS]
    for n, (k, v) in enumerate(items):
        comma = "," if n < len(items) - 1 else ""
        lines.append('      "%s": "%s"%s' % (k, v, comma))
    lines.append('    }')
    return nl.join(lines)


def merge(canonical_text, target_text):
    cblocks = race_blocks(canonical_text)
    tblocks = race_blocks(target_text)
    text = canonical_text
    merged, kept = [], []
    for race_id, (o, c, cdata) in sorted(cblocks.items(), key=lambda kv: kv[1][0], reverse=True):
        tdata = tblocks.get(race_id, (None, None, {}))[2]
        if not tdata:
            continue
        has_target = any(str(tdata.get(k, "")).strip() for k in FIELDS)
        has_canon = any(str(cdata.get(k, "")).strip() for k in FIELDS)
        if not has_target and has_canon:
            kept.append(race_id)
            continue
        new = dict(cdata)
        for k in FIELDS:
            if k in tdata:
                new[k] = tdata[k]
        if new == cdata:
            continue
        text = text[:o] + render_results(new) + text[c + 1:]
        merged.append(race_id)
    return text, merged, kept


def main():
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--lock", action="store_true")
    ap.add_argument("--target", default=os.path.join(ROOT, "index.html"))
    a = ap.parse_args()

    if not os.path.exists(CANON):
        print("정본 없음: %s" % CANON, file=sys.stderr)
        return 2
    if not os.path.exists(a.target):
        print("대상 없음: %s" % a.target, file=sys.stderr)
        return 2

    target = read(a.target)

    if a.lock:
        write(CANON, target)
        print("정본 갱신: %s (%d bytes)" % (CANON, len(target)))
        return 0

    canonical = read(CANON)
    rebuilt, merged, kept = merge(canonical, target)

    if a.check:
        if rebuilt == target:
            print("OK 정본과 같음 (합칠 결과 변화: %s)" % (", ".join(merged) or "없음"))
            return 0
        print("덮어쓰기 감지: 정본과 내용이 다릅니다. 복구 필요.")
        return 1

    if rebuilt == target:
        print("이미 정본과 같습니다 — 고칠 것 없음")
        return 0
    write(a.target, rebuilt)
    print("복구 완료: 결과 반영 %s / 정본 결과 유지 %s"
          % (", ".join(merged) or "없음", ", ".join(kept) or "없음"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
