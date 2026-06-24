#!/usr/bin/env python3
"""
fill_application.py — 연구조성활동비 지급신청서 자동 채움 (도장/이미지 보존)

핵심 목적
=========
기존 신청서(.docx)를 템플릿 삼아 텍스트만 안전하게 치환한다.
이때 문서에 박혀 있는 **도장(인감) 이미지가 절대 사라지지 않도록** 한다.

왜 이게 별도 스크립트인가
========================
python-docx로 문단 텍스트를 바꿀 때 흔히 "첫 run에 새 텍스트를 넣고 나머지
run의 텍스트를 비운다"는 방식을 쓴다. 그런데 도장 이미지는 보통 날짜 문단
('2025 년 11 월 14 일')의 한 run에 <w:drawing>으로 앵커되어 있다. 나머지 run을
비우다가 이 그림 run까지 건드리면 도장이 통째로 사라진다.

게다가 "이 run에 그림이 있나?"를 `'drawing' in run._r.xml` 같은 문자열 검사로
판정하면 안 된다. run XML을 직렬화하면 네임스페이스 선언
(`xmlns:a=".../drawingml/..."`)이 항상 들어가서 'drawing'이 늘 매칭돼 모든 run이
그림으로 오판되고, 결국 아무 치환도 일어나지 않는다.
→ 반드시 실제 <w:drawing>/<w:pict> "요소"의 존재로 판정해야 한다.

이 스크립트는 그 함정을 피해, 그림 run은 보존하고 텍스트 run만 치환한다.

사용법
======
  python fill_application.py \
      --template "기존_신청서.docx" \
      --out "새_신청서.docx" \
      --replacements replacements.json

replacements.json 형식:
  {
    "replacements": [
      ["콘래드서울 여의도", "광주 김대중컨벤션센터"],
      ["출장목적; 고혈압학회 참석", "출장목적; 대한고혈압학회 제64회 춘계학술대회 참석 (연제발표)"],
      ["학회명; 고혈압학회", "학회명; 대한고혈압학회 (제64회 춘계학술대회)"],
      ["기간; 2025년 11월7  일 ~  11 월 8 일", "기간; 2026년 5월22  일 ~  5 월 23 일"],
      ["■ 1. 출장비        □ 2. 학회등록비", "■ 1. 출장비        ■ 2. 학회등록비"],
      ["2025 년    11    월    14     일", "2026 년     6    월     9     일"]
    ]
  }

  old 문자열은 반드시 "현재 템플릿에 실제로 들어있는 그대로"여야 한다(공백 포함).
  먼저 --dump 으로 문단 텍스트를 그대로 출력해 보고 old를 복사해 쓰는 것을 권장한다.

진단/검증
=========
  --dump        : 모든 문단(본문+표) 텍스트를 그대로 출력 (old 문자열 확보용)
  --out 지정 시 : 저장 후 이미지 임베드 수(before/after)를 비교해, 그림이 하나라도
                  사라졌으면 0이 아닌 코드로 종료(=실패)한다. 도장 분실 자동 감지.
"""
import argparse
import json
import sys

from docx import Document
from docx.oxml.ns import qn


def iter_paras(doc):
    """본문 + 모든 표 셀의 문단을 순서대로 순회."""
    for p in doc.paragraphs:
        yield p
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    yield p


def run_has_drawing(r):
    """run 안에 실제 그림 요소(<w:drawing>/<w:pict>)가 있는지 — 네임스페이스 문자열이
    아니라 요소 존재로 판정한다(오판 방지의 핵심)."""
    return bool(r._r.findall('.//' + qn('w:drawing'))) or \
           bool(r._r.findall('.//' + qn('w:pict')))


def count_embeds(doc):
    """문서 전체의 이미지 임베드(r:embed) 참조 개수."""
    from docx.oxml.ns import nsmap
    xml = doc.element.xml
    # r:embed="rIdN" 패턴 수를 센다
    import re
    return len(re.findall(r'r:embed="[^"]+"', xml))


def safe_replace_in_para(p, old, new):
    """문단 p에서 old→new 치환. 그림이 있는 run은 절대 건드리지 않는다."""
    # 1) 한 run 안에 통째로 들어있으면 그 run만 수정 (서식 보존에 가장 안전)
    for r in p.runs:
        if old in r.text and not run_has_drawing(r):
            r.text = r.text.replace(old, new)
            return True
    # 2) 여러 run에 걸쳐 있으면, 그림 없는 텍스트 run들만 모아 처리
    text_runs = [r for r in p.runs if not run_has_drawing(r)]
    full = ''.join(r.text for r in text_runs)
    if old in full:
        new_full = full.replace(old, new)
        if text_runs:
            text_runs[0].text = new_full
            for r in text_runs[1:]:
                r.text = ''
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description="연구조성활동비 신청서 자동 채움(도장 보존)")
    ap.add_argument('--template', required=True, help='기존 신청서 .docx (도장 포함 권장)')
    ap.add_argument('--out', help='저장할 새 .docx 경로')
    ap.add_argument('--replacements', help='치환 목록 JSON 경로')
    ap.add_argument('--dump', action='store_true', help='문단 텍스트를 그대로 출력하고 종료')
    args = ap.parse_args()

    doc = Document(args.template)

    if args.dump:
        for i, p in enumerate(iter_paras(doc)):
            if p.text.strip():
                print(repr(p.text))
        return 0

    if not args.replacements or not args.out:
        ap.error('치환 모드에서는 --replacements 와 --out 이 모두 필요합니다.')

    with open(args.replacements, encoding='utf-8') as f:
        subs = json.load(f)['replacements']

    before = count_embeds(doc)

    paras = list(iter_paras(doc))
    report = []
    for old, new in subs:
        hits = sum(1 for p in paras if safe_replace_in_para(p, old, new))
        report.append((hits, old))
        if hits == 0:
            print(f"[경고] 치환 0건 — 템플릿에 이 문자열이 없음: {old!r}", file=sys.stderr)

    doc.save(args.out)

    after = count_embeds(Document(args.out))

    print("=== 치환 결과 ===")
    for hits, old in report:
        print(f"  {hits}건  <-  {old[:40]}")
    print(f"=== 이미지 임베드: before={before}, after={after} ===")
    if after < before:
        print(f"[실패] 이미지가 {before - after}개 사라졌습니다(도장 분실 가능). "
              f"치환 문자열이 그림이 앵커된 문단을 통째로 덮어썼는지 확인하세요.",
              file=sys.stderr)
        return 2
    print(f"[성공] {args.out} 저장 완료. 이미지/도장 보존됨.")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
