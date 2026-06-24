# Research Fund Claim Harness — 플러그인 마켓플레이스

학회 참석 후 **연구조성활동비(출장비·학회등록비 등) 지급신청**을 Phase 0~4로 자동화하는
Claude 플러그인이다. **영남대 의대 전용**으로, 수신처(`ioms@yu.ac.kr`)·출장허가원 포털 경로·
분기 규칙은 고정값이다. 사람마다 다른 **개인 정보(이름·직급·교실·서명)는 최초 1회
`profile.json` 설정**으로 분리되며, 패키지에는 특정 개인의 정보가 들어 있지 않다.

## 구성

```
research-fund-claim-marketplace/
├── .claude-plugin/marketplace.json        ← 마켓플레이스 매니페스트
└── research-fund-claim-harness/           ← 플러그인
    ├── .claude-plugin/plugin.json
    ├── skills/   (스킬 7개)
    │   ├── claim-orchestrator/            진입점·라우팅·게이트(+ submission_guide.md, profile.example.json)
    │   ├── profile-setup/                 최초 1회 개인 정보 → profile.json
    │   ├── conference-lookup/             Phase 0 학회 확인
    │   ├── receipt-collector/             Phase 1 폴더·영수증
    │   ├── travel-authorization/          Phase 2 출장허가원
    │   ├── application-writer/            Phase 3 신청서(+ fill_application.py)
    │   └── claim-email/                   Phase 4 제출 이메일
    └── agents/   (에이전트 5개)
        ├── conference-scout.md            Phase 0
        ├── receipt-organizer.md           Phase 1
        ├── travel-auth-checker.md         Phase 2
        ├── application-filler.md          Phase 3
        └── claim-email-drafter.md         Phase 4
```

## Phase 흐름

설정. (최초 1회) profile-setup → 본인 이름·직급·교실·영문 서명블록을 `profile.json`에 저장
0. 학회 이름 입력 → 웹서치로 공식 일정·장소 확인, 신청 항목 결정 (G0)
1. 학회 폴더 생성 → 영수증 수집·정리, 날짜·장소 정합성 점검 (G1)
2. 출장허가원(전자결재) 확보 → 출장지·기간 일치 검증 (G2)
3. 지급신청서 자동 작성 → **도장 보존**, 체크박스=영수증 일치 (G3)
4. 제출 이메일 초안 작성(미발송) → 항목·금액·첨부 명시 (G4)

## 설치 (Claude Code 기준)

1. 이 폴더(`research-fund-claim-marketplace`)를 git 저장소로 올리거나 로컬 경로로 둔다.
2. 마켓플레이스 추가: `/plugin marketplace add <이 저장소 경로 또는 URL>`
3. 플러그인 설치: `/plugin install research-fund-claim-harness@research-fund-claim`

> Cowork/데스크톱 앱에서는 설정 > Capabilities에서 플러그인/스킬을 관리한다.
> 개별 스킬만 빠르게 써보려면 각 스킬 폴더를 `.skill`로 묶어 설치해도 된다.

## 핵심 설계 포인트

- **도장 보존**: `application-writer/scripts/fill_application.py`는 실제 `<w:drawing>` 요소로
  그림 run을 판정해 인감 도장을 보존하고, 저장 후 이미지 수 before/after를 비교해 도장 분실을
  자동 감지한다(줄면 실패 종료).
- **반려 예방**: 과거 의과학연구소 회신에서 학습한 5대 반려 사유(체크박스-영수증 불일치,
  출장허가원 누락, 날짜 불일치, 분기 예산 소진, 도장 누락)를 제출 직전 점검한다.
- **영남대 전용 + 개인정보 분리**: 수신처·포털 경로·분기 규칙은 고정값이고, 사람마다 다른
  개인 정보는 `profile.json`(profile-setup으로 생성)에서 읽는다. 받는 사람은 처음에 본인 정보만
  한 번 입력하면 신청서·이메일이 본인 명의로 채워진다. 패키지에는 특정 개인의 정보가 없다.
- **설치 후 첫 사용**: "연구조성활동비 신청"이라고 말하면 프로필이 없을 때 자동으로 설정을 먼저 안내한다.

라이선스: MIT
