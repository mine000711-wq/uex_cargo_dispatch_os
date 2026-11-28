# 함선 측면 렌더 도구

RSI 공식 스토어 함선 페이지의 3D 홀로뷰어 모델(`.ctm`, OpenCTM)을 받아 Blender로
**좌현 정투영 · 검은 배경 · 폭 1920px PNG** 를 만든다. 함선 디자인은 Cloud Imperium Games 소유.
공유할 때는 팬 키트 규정대로 "Made by the Community" 고지를 넣을 것. 모델 파일 재배포 금지.

## 준비 (맥)

- Blender 5.x 를 `/Applications/Blender.app` 에 설치 (다른 위치면 `export BLENDER=/경로/Blender`)
- `python3` (표준 라이브러리만 사용, numpy 는 Blender 내장 파이썬이 씀)

## 실행

```sh
cd tools/ship_renders
python3 batch.py                 # urls.txt 의 131척: 모델 다운로드(약 320MB) + 렌더 → renders/*_side.png
python3 batch.py --only 274,41   # 특정 함선만 (ship-matrix id)
python3 batch.py --force         # 이미 있는 PNG 도 다시 렌더
python3 make_web_renders.py      # 앱용 ../../ships/*.webp + ../../ship_renders.js 재생성
blender -b --factory-startup -P contact_sheet.py -- renders sheet.png 0 44   # 썸네일 모음으로 방향 점검
```

`models/`, `renders/`, `ship_matrix.json`, `report.tsv` 는 gitignore 됨 (다시 생성 가능).

## 파일

| 파일 | 역할 |
|---|---|
| `ctm.py` | OpenCTM(RAW/MG1/MG2) 디코더 — 정점·삼각형만 읽음 |
| `render_side.py` | Blender 스크립트: `.ctm` → 좌현 정투영 렌더 (Workbench, 회색 + cavity). 인자: `in out [cam_x_sign] [margin] [width]`, 확장자 `.webp` 면 WebP |
| `batch.py` | `urls.txt` 를 돌며 다운로드 + 렌더, 결과 `report.tsv` |
| `make_web_renders.py` | 앱에 쓰는 22척 WebP(1600px, 여백 1%)와 `ship_renders.js` 생성 |
| `contact_sheet.py` | 렌더 썸네일 격자 (기수 방향 점검용) |
| `urls.txt` | `ship-matrix id|ctm URL` — 화물칸(cargocapacity>0) 있는 132척. Banu Merchantman 만 모델 없음(NONE) |

## 알아둘 것

- 모델 좌표: Y-up, 기수 +Z, 단위 cm. 렌더 시 Blender Z-up 으로 바꾸고 카메라를 -X(좌현)에 둠 → 기수가 이미지 왼쪽.
- 앱(`uex_cargo_dispatch_os.html`)은 좌우 반전해서 기수가 오른쪽을 보게 그림 (기존 외곽선 도식과 같은 방향).
- `urls.txt` 의 URL 은 2026-11-28 에 각 스토어 페이지를 열어 홀로뷰어가 불러오는 모델 주소를 기록한 것.
  새 함선을 추가하려면 해당 스토어 페이지에서 같은 방법으로 `.ctm` 주소를 찾아 한 줄 추가.
- 화물 용량은 공식 ship-matrix(`https://robertsspaceindustries.com/ship-matrix/index`) 의 `cargocapacity` 기준.
