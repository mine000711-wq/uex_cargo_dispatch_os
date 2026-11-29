# 함선 정측면과 상면 참고 자료 (2026-11-29)

**참고 자료로만 씀.** 따라 그리거나 비율을 맞출 때만 보고, 이미지 자체는 앱에 넣지 않는다.
컨셉아트와 비스듬한 각도의 단면도는 뺐다.

그림 파일은 `reference/orthographic/` 에 있고, git에는 올리지 않는다 (`.gitignore`).
기수 방향: 측면은 기수가 왼쪽 (좌현에서 본 모습), 상면은 기수가 왼쪽.

## 1. FleetYards 정측면과 상면 렌더 (23척 모두)

- 파일: `<함선>_side.webp` (좌현 정측면), `<함선>_top.webp` (바로 위에서 본 모습). 가로 2000px, 배경 투명, 회색 모델.
- 출처: `https://api.fleetyards.net/v1/models/<slug>/` 의 `media.portView`, `media.topView` (사이트 `https://fleetyards.net/ships/<slug>/`)
- 사용 조건은 사이트에 적혀 있지 않다. 함선 디자인 저작권은 Cloud Imperium.

| 앱 함선 이름 | 파일 이름 앞부분 | FleetYards slug |
|---|---|---|
| Drake Ironclad | drake_ironclad | drak-ironclad |
| Drake Ironclad Assault | drake_ironclad_assault | drak-ironclad-assault |
| Drake Caterpillar | drake_caterpillar | drak-caterpillar |
| Drake Cutlass Black | drake_cutlass_black | drak-cutlass-black |
| Drake Cutter | drake_cutter | drak-cutter |
| MISC Hull C | misc_hull_c | misc-hull-c |
| MISC Hull B | misc_hull_b | misc-hull-b |
| MISC Starlancer MAX | misc_starlancer_max | misc-starlancer-max |
| MISC Freelancer MAX | misc_freelancer_max | misc-freelancer-max |
| MISC Hull A | misc_hull_a | misc-hull-a |
| Crusader C2 Hercules | crusader_c2_hercules | crus-c2-hercules |
| Crusader M2 Hercules | crusader_m2_hercules | crus-m2-hercules |
| Crusader A2 Hercules | crusader_a2_hercules | crus-a2-hercules |
| Crusader C1 Spirit | crusader_c1_spirit | crus-c1-spirit |
| RSI Galaxy | rsi_galaxy | rsi-galaxy |
| RSI Hermes | rsi_hermes | rsi-hermes |
| RSI Constellation Taurus | rsi_constellation_taurus | rsi-constellation-mk-iv-taurus |
| RSI Zeus Mk II CL | rsi_zeus_mk_ii_cl | rsi-zeus-mk-ii-cl |
| Gatac Railen | gatac_railen | gama-railen (측면은 날개를 편 자세라 위아래로 김) |
| Anvil Liberator | anvil_liberator | anvl-liberator |
| Argo RAFT | argo_raft | argo-raft |
| Banu Merchantman | banu_merchantman | banu-merchantman |
| Anvil Carrack | anvil_carrack | anvl-carrack |

## 2. Star Citizen Wiki 내부 평면도와 단면도 (CC BY-SA 4.0)

| 파일 | 보는 방향 | 원본 | 작성자 |
|---|---|---|---|
| crusader_c2_hercules_deck_lower_top.png | 위에서, 아래층 | https://starcitizen.tools/File:C2_Hercules_Starlifter_-_Interior_Map_-_Lower_Deck.png | Alistair3149 |
| crusader_c2_hercules_deck_upper_top.png | 위에서, 위층 | https://starcitizen.tools/File:C2_Hercules_Starlifter_-_Interior_Map_-_Upper_Deck.png | Alistair3149 |
| drake_cutlass_black_deck_top.png | 위에서 | https://starcitizen.tools/File:Cutlass_Black_-_Interior_Map.png | Alistair3149 |
| anvil_carrack_section_side.png | 측면 단면 (LCARS 풍) | https://starcitizen.tools/File:Carrack_display.png | Momijisu |

## 3. 화물 격자의 실제 위치: Motherlode (22척, Merchantman 없음)

- 사이트: https://cryon.rocks/ops/cargo (게임 파일에서 뽑은 화물 격자와 선체 모델을 3D로 보여줌)
- 데이터: 페이지 안에 함선별 `grids` 목록이 들어 있음. 격자마다
  - `size`: 칸 수 [가로, 세로(앞뒤), 높이], 한 칸 = 1.25 m
  - `transform`: 3x4 행렬 (회전 + 위치, 단위 m). 게임 좌표: x 좌우, y 앞뒤(+가 기수), z 위아래
  - `scu`, `maxContainerScu`(들어가는 가장 큰 상자), `external`(바깥 격자 여부)
- 선체 모델: `modelUrl` 의 .glb (외곽만 있는 단순 모델). glTF 좌표라 (x, 위, 앞뒤 반대) 로 들어 있어서, 게임 좌표로 바꾸려면 (x, -z, y) 로 바꿔야 격자와 맞음
- 22척 모두 격자 SCU 합계가 앱의 화물량과 같음
- 받아 둔 것: `orthographic/cargo_grids/motherlode_grids.json` (22척 격자 데이터), `<클래스명>_grids.png` (측면과 상면에 격자를 주황 상자로 겹친 확인용 그림), `render_grids.py` (그 그림을 만드는 스크립트)
- 확인 안 된 것: 격자 상자의 기준점을 바닥 가운데로 가정했음. 그림으로 보면 대부분 선체 안에 잘 들어가지만, Railen은 모델이 날개를 편 자세라 확인이 어려움
- 사용 조건은 사이트에 적혀 있지 않음

## 4. 내부 구조 (벽, 방, 통로)

- 23척 전부를 같은 방식으로 다룬 내부 도면은 찾지 못함
- 위에서 본 층별 평면도는 위 2번의 C2 Hercules, Cutlass Black 뿐
- maps.adi.sc 는 Carrack, Caterpillar, Constellation, Hercules, Hermes, Hull C, Starlancer 의 층별 내부를 3D로 보여줌 (그림 파일은 아님)

## 뺀 것

- 컨셉아트, 홍보용 비스듬한 단면도: Ironclad, Cutter, Railen, Zeus CL, Constellation Taurus, Caterpillar, Galaxy, Liberator (모두 Cloud Imperium IP)
- maps.adi.sc: 3D로 돌려 보는 지도라 정측면이나 상면 그림이 아님
