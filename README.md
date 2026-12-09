# RACQUET FIT | 테니스 라켓 추천 RAG 챗봇

## 1. RAG 챗봇 개요

### 1.1. 개요

테니스 라켓을 고를 때는 모델명 뒤에 붙는 ‘Lite’나 ‘Pro’ 한 단어도 중요하다. 같은 Blade 100이라도 일반형과 Pro는 길이와 스트링 패턴이 다르다. 제품 이름만 보고 차이를 짐작하는 대신, 관심 있는 두 라켓의 스펙을 한 화면에서 비교하고 싶어 이 챗봇을 만들었다.

테니스를 처음 시작하는 사람은 원하는 무게를 정확히 몰라도 ‘입문자용 던롭라켓 추천’처럼 질문할 수 있다. 챗봇은 추천 모델의 무게와 헤드 면적을 보여 주고, 비슷한 무게에서도 어떤 모델이 스핀이나 파워를 원하는 사람에게 맞는지 설명한다. 이미 사용하는 라켓이 있는 사람은 모델명을 직접 입력해 교체를 고민하는 라켓과 비교할 수 있다.

교수님 실습 프로젝트를 바탕으로 라켓 한 모델의 한 세대를 검색 문서 한 건으로 구성했다. 사용자가 질문하면 관련 문서를 검색해 Gemini에 전달하고, 답변에는 참고한 문서의 제목과 URL을 표시하도록 했다. 국가별 공식 페이지에 적힌 값이 다르면 그 차이도 답변에 드러나도록 했다.

### 1.2. Golden 질문-응답 데이터

아래 표는 추천과 모델 비교가 각각 성공했다고 판단할 기준이다. 두 문답은 평가용으로만 사용하며 검색 문서나 시스템 프롬프트에는 넣지 않았다.

| 구분 | 질문 | 기대되는 응답 |
|---|---|---|
| Golden QA 1 | 입문자용 던롭라켓 추천 | Dunlop SX 300 Lite와 FX 500 Lite를 후보로 제시한다. 두 모델 모두 2025년형이며 스트링 미포함 270g, 헤드 면적 100in², 밸런스 330mm다. 다루기 쉬운 무게를 공통 추천 이유로 설명하고 스핀을 원하면 SX, 파워를 원하면 FX를 제안한다. 각 모델의 근거가 된 보도자료를 표시한다. |
| Golden QA 2 | 블레이드 100 일반모델과 pro 모델을 비교 | 2026년형 Wilson Blade 100 V10과 Blade 100 Pro V10을 식별한다. 일반형과 Pro의 스트링 미포함 무게는 각각 300g과 295g, 포함 무게는 316g과 310g이다. 길이는 27in와 27.25in, 스트링 패턴은 16×19와 16×20이다. 일반형의 밸런스는 320mm다. Pro는 일본 자료 320mm와 호주 자료 330mm가 달라 단일 값으로 확정할 수 없다고 설명하고 제품 출처를 표시한다. |

## 2. 지식 구축

### 2.1. 수집한 데이터의 기본 정보

2026년 12월 2일 기준으로 5개 브랜드에서 **93건**을 정리했다. 한 건은 브랜드·모델명·세대 연도의 조합이다. 데이터에 기록된 연도별로는 2024년 28건, 2025년 33건, 2026년 32건이다. 이 중 69건은 제품 세대 출시연도, HEAD의 24건은 제조사 카탈로그에 표시된 모델 연도를 사용했다.

처음에는 Tennis Warehouse의 라켓 목록에서 개별 상품 정보를 수집하려 했다. 상품 링크 408개를 찾았지만 상세 페이지 요청에서 HTTP 406 응답을 받아 저장한 상품은 0건이었다. 이후 제조사 제품 페이지·시리즈 소개·보도자료·카탈로그에서 모델별 값을 직접 정리했다. 아래 표는 최종 원본 파일의 `source`(스펙 근거)와 `release_source`(연도 근거)를 기준으로 집계했다. [최초 수집 대상](https://www.tennis-warehouse.com/Tennis_Racquets/catpage-RACQUET.html) · [최종 원본 데이터](data/tennis_racquets.json)

| 브랜드 | 건수 | 수집한 사이트와 자료의 역할 |
|---|---:|---|
| HEAD | 25 | Gravity MP 1건은 HEAD 공식 제품 페이지를 사용했다. 나머지 24건은 PlentyONE CDN에 게시된 제조사 자료 **HEAD Club Katalog 2026**의 PDF 47~51쪽에서 정리했다. 파일명의 2026과 각 라켓의 모델 연도를 구분했다. |
| Dunlop | 22 | 스미토모 고무공업(Sumitomo Rubber Industries) 일본 기업 사이트의 던롭 테니스 보도자료 4건을 사용했다. CX는 2024년형과 2026년형을 구분했고, SX와 FX는 각 시리즈 발표 자료에 연결했다. 보도자료 게시 연도와 출시 세대 연도가 다를 수 있다. |
| Babolat | 19 | Babolat 미국 사이트의 Pure Drive·Pure Strike·Pure Aero 컬렉션에서 스펙 출처를 기록했다. Pure Strike와 Pure Aero의 연도는 Babolat의 세대 소개 자료에 연결했다. Pure Drive 7건의 2025년형 근거는 테니스 전문 매체 **Tennis.com**의 11세대 프리뷰다. |
| Yonex | 17 | Yonex 글로벌 사이트에서 EZONE 8건과 VCORE 9건을 정리했다. 시리즈 페이지는 스펙의 출처로, 같은 사이트의 신제품 발표 기사는 세대 연도의 출처로 각각 저장했다. |
| Wilson | 10 | Blade V10의 스펙 출처는 Wilson 일본 시리즈 페이지 6건, 미국 개별 제품 페이지 3건, 호주 개별 제품 페이지 1건이다. 세대 연도는 공통으로 Wilson의 Blade V10 소개 페이지에 연결했다. Blade 100 Pro는 일본과 호주의 밸런스 표기가 달라 비고에 두 값을 기록했다. |

<details>
<summary><b>모델별 수집처 전체 보기 — 스펙과 연도에 사용한 원문 링크</b></summary>

| 브랜드 | 모델 연도 | 수록 모델 | 건수 | 스펙 출처 | 연도 출처 |
|---|---:|---|---:|---|---|
| Babolat | 2024 | Pure Strike 97 Gen4, Pure Strike 98 16x19 Gen4, Pure Strike 98 18x20 Gen4, Pure Strike 100 16x19 Gen4, Pure Strike 100 16x20 Gen4, Pure Strike Team Gen4 | 6 | [www.babolat.com](https://www.babolat.com/us/tennis/collections/pure-strike.html) | [www.babolat.com](https://www.babolat.com/us/news-articles-blog-pure-strike-2024/pure-strike-2024.html) |
| Babolat | 2025 | Pure Drive Gen11, Pure Drive 98 Gen11, Pure Drive + Gen11, Pure Drive Team Gen11, Pure Drive Lite Gen11, Pure Drive S Lite Gen11, Pure Drive 107 Gen11 | 7 | [www.babolat.com](https://www.babolat.com/us/tennis/collections/pure-drive.html) | [www.tennis.com](https://www.tennis.com/news/articles/racquet-preview-babolat-pure-drive-2025-user-friendly-stable-11th-generation-big-hitting) |
| Babolat | 2026 | Pure Aero Gen9, Pure Aero 98 Gen9, Pure Aero + Gen9, Pure Aero Team Gen9, Pure Aero Lite Gen9, Pure Aero S Lite Gen9 | 6 | [www.babolat.com](https://www.babolat.com/us/tennis/collections/pure-aero.html) | [www.babolat.com](https://www.babolat.com/us/pure-aero-2026.html) |
| Dunlop | 2024 | CX 200 Tour, CX 200, CX 200 LS, CX 200 OS, CX 400 Tour, CX 400, CX 200 Tour 18x20 | 7 | [스미토모 보도자료 2023_sp82](https://www.srigroup.co.jp/newsrelease/2023/sp/2023_sp82.html) | 같은 자료 |
| Dunlop | 2025 | SX 300 Tour, SX 300, SX 300 LS, SX 300 Lite | 4 | [스미토모 보도자료 2024_sp82](https://www.srigroup.co.jp/newsrelease/2024/sp/2024_sp82.html) | 같은 자료 |
| Dunlop | 2025 | FX 500 Tour, FX 500, FX 500 LS, FX 500 Lite | 4 | [스미토모 보도자료 2025_sp67](https://www.srigroup.co.jp/newsrelease/2025/sp/2025_sp67.html) | 같은 자료 |
| Dunlop | 2026 | CX 200 Tour, CX 200, CX 200 LS, CX 200 OS, CX 400 Tour, CX 400, CX 200 18x20 | 7 | [스미토모 보도자료 2026_sp51](https://www.srigroup.co.jp/newsrelease/2026/sp/2026_sp51.html) | 같은 자료 |
| HEAD | 2024 | Extreme Pro, Extreme MP, Extreme MP L, Extreme Team, Extreme Elite | 5 | [HEAD 카탈로그 PDF 49쪽](https://cdn02.plentyone.com/5i8a1zhd8df2/frontend/2026/Teamsport/HEADClubKatalog2026.pdf#page=49) | 같은 자료 |
| HEAD | 2024 | Boom Pro, Boom MP, Boom MP L, Boom Team, Boom Team L | 5 | [HEAD 카탈로그 PDF 50쪽](https://cdn02.plentyone.com/5i8a1zhd8df2/frontend/2026/Teamsport/HEADClubKatalog2026.pdf#page=50) | 같은 자료 |
| HEAD | 2024 | Speed Pro, Speed MP, Speed MP L, Speed Team, Speed PWR | 5 | [HEAD 카탈로그 PDF 51쪽](https://cdn02.plentyone.com/5i8a1zhd8df2/frontend/2026/Teamsport/HEADClubKatalog2026.pdf#page=51) | 같은 자료 |
| HEAD | 2025 | Radical Pro, Radical MP, Radical Team, Radical Team L, Radical Elite | 5 | [HEAD 카탈로그 PDF 47쪽](https://cdn02.plentyone.com/5i8a1zhd8df2/frontend/2026/Teamsport/HEADClubKatalog2026.pdf#page=47) | 같은 자료 |
| HEAD | 2025 | Gravity Pro, Gravity Tour, Gravity MP L, Gravity Team | 4 | [HEAD 카탈로그 PDF 48쪽](https://cdn02.plentyone.com/5i8a1zhd8df2/frontend/2026/Teamsport/HEADClubKatalog2026.pdf#page=48) | 같은 자료 |
| HEAD | 2025 | Gravity MP | 1 | [www.head.com](https://www.head.com/product/gravity-mp-2025-231125) | 같은 자료 |
| Wilson | 2026 | Blade 100 Pro V10 | 1 | [au.wilson.com](https://au.wilson.com/products/blade-100-pro-v10-tennis-racket) | [mas.wilson.com](https://mas.wilson.com/pages/wilson-blade-v10-racket) |
| Wilson | 2026 | Blade 98 16x19 V10, Blade 98 18x20 V10, Blade 98S V10, Blade 100L V10, Blade 100UL V10, Blade 104 V10 | 6 | [jp.wilson.com](https://jp.wilson.com/pages/tennis-rackets-blade-v10) | [mas.wilson.com](https://mas.wilson.com/pages/wilson-blade-v10-racket) |
| Wilson | 2026 | Blade 100 V10 | 1 | [www.wilson.com](https://www.wilson.com/en-us/products/blade-100-v10-tennis-racket-wr20820) | [mas.wilson.com](https://mas.wilson.com/pages/wilson-blade-v10-racket) |
| Wilson | 2026 | Blade 98 Pro 16x19 V10 | 1 | [www.wilson.com](https://www.wilson.com/en-us/products/blade-98-pro-16x19-v10-tennis-racket-wr20760) | [mas.wilson.com](https://mas.wilson.com/pages/wilson-blade-v10-racket) |
| Wilson | 2026 | Blade 98 Pro 18x20 V10 | 1 | [www.wilson.com](https://www.wilson.com/en-us/products/blade-98-pro-18x20-v10-tennis-racket-wr20770) | [mas.wilson.com](https://mas.wilson.com/pages/wilson-blade-v10-racket) |
| Yonex | 2025 | EZONE 98, EZONE 100, EZONE 100L, EZONE 98 TOUR, EZONE 98L, EZONE 105, EZONE 110, EZONE 115 | 8 | [www.yonex.com](https://www.yonex.com/ezone) | [www.yonex.com](https://www.yonex.com/news/play-full-power-with-the-all-new-yonex-ezone/) |
| Yonex | 2026 | VCORE 95, VCORE 98, VCORE 98+, VCORE 98L, VCORE 98 TOUR, VCORE 100, VCORE 100+, VCORE 100L, VCORE 100D | 9 | [www.yonex.com](https://www.yonex.com/vcore) | [www.yonex.com](https://www.yonex.com/news/new-vcore-racquet-series-spin-access-granted/) |

</details>

**원본 한 건에 기록한 항목**

| 구분 | JSON 필드 | 기록 기준 |
|---|---|---|
| 모델 식별 | `id`, `brand`, `model` | 같은 이름의 다른 세대도 구분하도록 고유 ID를 부여한다. |
| 연도와 출처 | `release_year`, `release_year_basis`, `source`, `release_source`, `checked_on` | 세대 연도, 연도를 정한 기준, 스펙 URL, 연도 URL, 자료 확인일을 기록한다. |
| 크기와 무게 | `head_size_sq_in`, `length_in`, `unstrung_weight_g`, `strung_weight_g`, `balance_mm`, `beam_mm` | 헤드 면적은 제곱인치, 길이는 인치, 무게는 g, 밸런스와 프레임 두께는 mm로 저장한다. 스트링 장착 전후의 무게를 별도로 기록한다. |
| 설계와 사용자 | `string_pattern`, `manufacturer_swingweight_kg_cm2`, `stiffness_ra`, `style`, `manufacturer_target`, `notes` | 스트링 패턴, 제조사 표기 스윙웨이트, 강성, 제품군 특성, 대상 사용자, 자료 간 차이를 기록한다. 확인할 수 없는 수치에는 `null`을 사용한다. |

### 2.2. 지식 구축을 위한 JSON 스키마

검색의 단위는 라켓 한 건이다. 예를 들어 원본의 첫 레코드에는 Yonex, EZONE 98, 2025가 각각 별도 필드에 들어 있다. 변환 코드는 세 값을 조합해 제목을 만들고, 305g이 스트링 미포함 무게임을 본문에 명시한다. 검색 문서의 최상위 키와 원본의 대응 관계는 다음과 같다.

| 검색 문서의 키 | 자료형 | 원본에서 만드는 방법 |
|---|---|---|
| `id` | 문자열 | 원본 ID를 그대로 사용한다. 예시는 `racquet_001`이다. |
| `title` | 문자열 | 브랜드·모델명·연도를 결합한다. 예시는 `Yonex EZONE 98 (2025)`이다. |
| `content` | 문자열 | 모델, 연도, 값이 있는 스펙을 항목명·단위와 함께 줄 단위로 연결한다. 비고가 있으면 추가하고 마지막 줄에 연도 근거 URL을 넣는다. |
| `source` | 문자열(URL) | 원본의 스펙 출처를 복사한다. EZONE 98의 경우 Yonex의 EZONE 시리즈 페이지다. |
| `specs` | 객체 | 원본 레코드를 통째로 보관한다. 수치 검색에서 `specs.unstrung_weight_g`와 같은 숫자 필드를 직접 비교한다. |

변환 시 ID와 브랜드·모델·연도 조합의 중복, 연도 범위, 출처 URL 형식, 무게와 헤드 면적의 양수를 검사한다. 문서 93건의 제목과 본문을 768차원 벡터로 표현하고, 인덱스에는 각 문서와 벡터를 한 쌍으로 저장한다. 일반 질문은 코사인 유사도 상위 3건 중 0.6 이상인 문서를 사용한다. 명시적인 수치 추천 질문은 조건을 만족한 후보를 먼저 찾은 뒤 유사도순으로 정렬해 전달한다. [변환 코드](data/build_documents.py) · [검색 문서 93건](data/racquet_documents.json) · [검색 코드](retrieval_service.py)

## 3. 지침

시스템 프롬프트에는 챗봇의 역할, 근거로 사용할 수 있는 자료의 범위, 답변에 표시할 항목을 작성했다. Gemini는 검색된 문서에서 직접 확인한 내용으로 한국어 답변을 작성하고, 사용한 문서의 제목과 출처 URL을 표시한다. 질문에 답할 근거가 없으면 “제공된 문서에서는 확인할 수 없습니다.”라고 답하도록 했다.

라켓에 맞게 구체화한 부분은 **스펙을 읽는 기준**이다. 추천 이유에는 사용자가 요구한 조건과 제품 수치를 함께 제시하고, 무게는 스트링 포함 여부를 밝혀야 한다. 제조사 스윙웨이트는 측정 조건이 불명확할 수 있어 스트링 장착 후 실측값과 같은 값으로 취급하지 않도록 했다. 데이터가 비어 있으면 추정하지 않고 확인 불가로 표시한다.

실행 시에는 시스템 지침과 별도로 검색 문서의 ID·제목·출처·본문을 묶어 사용자 질문과 함께 전달한다. 수치 검색에서는 조건을 통과한 후보 수와 해당 후보 안에서 추천하라는 문구를 추가한다. Gemini에 보내기 직전 시스템 지침과 최종 사용자 프롬프트를 콘솔에 출력해 실제로 어떤 문서를 근거로 삼았는지 확인할 수 있다. [시스템 프롬프트](llm_service.py) · [참고 문맥 구성 코드](app.py)

## 4. 테스트 결과

1.2절과 같은 질문을 웹 화면에 입력해 받은 응답이다. 아래 표에는 저장된 실행 화면의 문구를 옮겼으며, 화면 폭에 따른 자동 줄바꿈만 정리했다.

| 구분 | 질문 | 실제 챗봇 응답 |
|---|---|---|
| Golden QA 1 | 입문자용 던롭라켓 추천 | 입문자에게는 무게가 가볍고 다루기 쉬운 다음의 라켓들을 추천합니다.<br><br>1. Dunlop SX 300 Lite (2025)<br>- 스펙: 스트링 미포함 공칭 무게 270g, 헤드 사이즈 100 sq.in., 밸런스 330mm<br>- 이유: 가벼운 무게(270g)로 입문자가 다루기에 부담이 적으며, 스핀 성능에 특화된 라켓입니다.<br>- 출처: https://www.srigroup.co.jp/newsrelease/2024/sp/2024_sp82.html (문서: Dunlop SX 300 Lite (2025))<br><br>2. Dunlop FX 500 Lite (2025)<br>- 스펙: 스트링 미포함 공칭 무게 270g, 헤드 사이즈 100 sq.in., 밸런스 330mm<br>- 이유: 가벼운 무게(270g)를 갖추고 있으며, 파워를 보조하는 설계 특성을 가지고 있어 입문자에게 적합합니다.<br>- 출처: https://www.srigroup.co.jp/newsrelease/2025/sp/2025_sp67.html (문서: Dunlop FX 500 Lite (2025)) |
| Golden QA 2 | 블레이드 100 일반모델과 pro 모델을 비교 | Wilson Blade 100 V10(2026)과 Wilson Blade 100 Pro V10(2026)의 비교 정보입니다.<br><br>\* Wilson Blade 100 V10 (2026)<br>　\* 스트링 미포함 공칭 무게: 300g<br>　\* 스트링 포함 무게: 316g<br>　\* 길이: 27in<br>　\* 밸런스: 320mm<br>　\* 스트링 패턴: 16x19<br>\* Wilson Blade 100 Pro V10 (2026)<br>　\* 스트링 미포함 공칭 무게: 295g<br>　\* 스트링 포함 무게: 310g<br>　\* 길이: 27.25in<br>　\* 밸런스: 확인 불가 (일본 320mm, 호주 330mm로 불일치)<br>　\* 스트링 패턴: 16x20<br><br>두 모델 모두 컨트롤과 안정감을 강조하는 제품군입니다.<br><br>참고 문서:<br>\* Wilson Blade 100 Pro V10 (2026) (https://au.wilson.com/products/blade-100-pro-v10-tennis-racket)<br>\* Wilson Blade 100 V10 (2026) (https://www.wilson.com/en-us/products/blade-100-v10-tennis-racket-wr20820) |

![Golden QA 1 던롭 입문자 라켓 추천 실행 화면](docs/images/dunlop.webp)

![Golden QA 2 Wilson Blade 일반형과 Pro 비교 실행 화면](docs/images/blade.webp)

첫 번째 결과는 무게가 같은 두 모델을 스핀과 파워라는 서로 다른 이유로 추천했다. 두 번째 결과는 두 모델의 무게와 길이를 구분했고, Pro의 밸런스는 두 국가의 수치를 함께 제시했다. 두 사례 모두 답변에 참고 문서를 표시했다.

## 5. 결론 및 느낀점

라켓 자료를 정리하면서 가장 까다로웠던 점은 같은 항목처럼 보이는 숫자가 실제로는 다른 조건에서 나온다는 점이었다. Blade 100 일반형만 해도 스트링을 매기 전에는 300g, 매고 나면 316g이다. 두 값을 따로 저장하고 질문에도 어느 무게를 기준으로 삼았는지 밝히는 것이 추천 문장을 길게 쓰는 것보다 중요했다.

검색에서도 숫자의 의미를 정확히 읽어야 했다. 헤드 면적 100제곱인치에서 무게를 ‘300g 이하’로 두면 후보가 40개였지만 ‘300g 미만’으로 바꾸면 25개였다. 연도 범위를 무게와 함께 적용하도록 수정한 뒤 ‘2025년 이후 300g 이하 추천’의 후보는 62개에서 44개로 줄었고 모두 2025년형 또는 2026년형이었다. ‘헤드 100제곱인치, 300g 이하 추천’에는 브랜드 전체에서 40개가 남았고, HEAD 브랜드까지 지정하면 9개가 남았다. ‘300g 이하 커피 원두 추천’에는 라켓을 검색하거나 답변 모델을 호출하지 않고 근거가 없다고 응답했다. 음식·음료 표현을 구분하는 규칙은 일부 단어를 대상으로 하므로, 다음에는 다른 제품군의 질문에서도 거절이 제대로 작동하는지 평가하고 싶다.

<details>
<summary>프로젝트 실행 방법</summary>

Python 가상환경을 활성화한 뒤 프로젝트 최상위 폴더에서 실행한다.

```bash
python -m pip install fastapi uvicorn python-dotenv google-genai
```

`app.py`와 같은 폴더에 `.env` 파일을 만들고 본인의 Gemini API 키를 설정한다. 이 파일은 GitHub 업로드에서 제외한다.

```dotenv
GEMINI_API_KEY=본인의_API_키
```

```bash
python app.py
```

콘솔에 `사용할 문서 인덱스 수: 93`과 서버 시작 완료 메시지가 뜨면 브라우저에서 <http://127.0.0.1:8010>에 접속한다. 최초 실행에는 문서 임베딩을 생성할 시간이 필요하다. 라켓 원본 데이터를 수정한 경우 `python data/build_documents.py`를 실행한 뒤 서버를 재시작한다.

</details>
