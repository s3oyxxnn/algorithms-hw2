# 구현 계획: URL 단축기

현재 `src/base62.py`와 `tests/test_base62.py`는 1단계 결과로 유지한다. 이후 각 단계에서는 먼저 해당 기능의 테스트를 작성하고, 그 테스트가 요구사항을 구체화한 다음에만 구현한다. 해시 기반 자료구조에서 Python 내장 `dict`, `set`, `hash()`는 사용하지 않는다.

## 4단계 — 테스트 먼저: 해시 테이블과 단축기 (#4)

**따를 명세:** 2절(base62), 3절(해시 테이블), 4절(단축기), 6절(경계 사례).

**테스트를 먼저 작성**

1. `tests/test_hash_table.py`에 `HashTable`의 기본 생성, 문자열 키 저장·조회, 없는 키의 `KeyError`, 같은 키 덮어쓰기와 길이, 충돌 후 조회, 재해시 후 기존 항목 조회를 검증하는 `HashTableTests`를 작성한다.
2. 경계 사례에 맞춰 버킷 8개에서 `https://yonsei.ac.kr`와 `https://google.com`의 충돌, `max_load=0.75`에서 일곱 번째 항목을 넣었을 때 용량 16으로 확장되는 동작, `max_load=None`일 때 확장하지 않는 동작을 테스트한다.
3. `tests/test_shortener.py`에 `URLShortener`의 첫 코드 `"0"`, 다음 새 URL의 `"1"`, 중복 URL의 기존 코드 반환, 역방향 확장, 미등록 코드의 `KeyError`, URL 검증의 `ValueError`를 테스트한다. 잘못된 URL 사례는 빈 문자열, 공백, 내부 공백, 비 HTTP(S) 스킴, 호스트 누락, 2048자 초과를 포함한다.
4. 테스트의 기대값을 SPEC 6절과 대조해 누락을 보완한 뒤 구현에 착수한다.

**그 다음 구현**

- `src/hash_table.py`: `HashTable(capacity=8, max_load=0.75)`. 공개 인터페이스는 `table[key] = value`, `table[key]`, `key in table`, `len(table)`로 한다. 별도 체이닝, 호너 문자열 해시, 값 갱신, 지정 적재율 초과 시 2배 확장과 재배치를 구현한다. `max_load=None`은 자동 확장을 끈다.
- `src/shortener.py`: `URLShortener(table_type="chaining", capacity=8, max_load=0.75)`, `shorten(url) -> str`, `expand(code) -> str`. URL→코드와 코드→URL은 `HashTable` 두 개로 관리한다. 코드는 해시값이 아닌 증가하는 정수 일련번호를 `base62.encode`로 변환한다. 입력 URL은 앞뒤 공백을 제거하고 SPEC의 스킴·호스트·길이·공백 규칙으로 검증한다.
- `tests/test_hash_table.py`와 `tests/test_shortener.py`를 그대로 둔 채 구현하고 `make test`로 확인한다.

## 5단계 — 규칙 검사와 에이전트 지침 (#5)

**따를 명세:** 3절(금지된 내장 자료구조와 해시), 4절(단축 코드 생성), 5절(표준 라이브러리만 사용), 6절(요구 동작).

**검사 기준을 먼저 정리하고 지침 작성**

1. 현재 `src/`를 대상으로 `dict`, `set`, 내장 `hash()` 사용 여부를 점검하고 기준 결과를 기록한다.
2. `.github/copilot-instructions.md`에 다음 규칙을 적는다: 코드 작성 전 SPEC.md 읽기, `src/`에서 `dict`·`set`·내장 `hash()` 금지(직접 만든 해시 테이블 사용), URL 해시로 짧은 코드를 만들지 않기, 테스트를 구현보다 먼저 쓰기, 수정 후 `make test` 결과 보여 주기, 테스트가 실패하면 테스트가 아니라 코드를 수정하기, 표준 라이브러리 외 의존성 금지, `feature/<이슈번호>-<이름>` 브랜치·"Step N: 한 일 (#번호)" 커밋·develop 머지·push 규칙, 변경 내용은 세 줄 이내로 요약하기.
3. 새 채팅에서 해당 지침이 적용되는지 확인하고 `src/`를 다시 검사한다. 발견한 위반은 지침을 따르도록 고치고 `make test`를 실행한다.

## 6단계 — 체이닝 탐색 비용 실험 (#6)

**따를 명세:** 3절(체이닝·호너 해시), 6절(확장과 조회 경계 사례).

**실험 검증을 먼저 작성**

1. `tests/test_probe_experiment.py`에 적재율 0.25부터 4까지 실험 설정과 평균 탐색 노드 수 집계, 이론값 계산, 결과 행 개수·열, SVG 생성의 기본 검증을 작성한다.
2. 성공 탐색의 이론값 `1 + α/2`, 실패 탐색의 이론값 `α`와 실험 측정값을 각각 비교하도록 한다.

**그 다음 실험 구현**

- `experiments/probe_experiment.py`: `run_experiment(load_factors, trials, seed)`, `theoretical_cost(load_factor)`, `write_svg(results, output_path)`, `main()`을 둔다. 칸 수는 4093으로 고정하고 `HashTable(capacity=4093, max_load=None)`을 사용한다. 같은 키로 적재율 0.25~4의 체이닝 노드 비교 수를 평균 낸다. 외부 라이브러리는 쓰지 않는다.
- 결과(적재율, 성공 실험값, 성공 이론값, 실패 실험값, 실패 이론값)는 `experiments/results.csv`에 저장하고, 표는 명령행에 출력하며, SVG 그래프는 `experiments/probe_results.svg`에 생성한다. Makefile의 기존 `make experiment` 명령으로 실행한다.
- 테스트와 `make experiment`를 실행해 표의 측정·이론 열과 SVG 산출물을 확인한다. 이론과 차이가 있으면 원인과 해석을 보고할 수 있게 결과를 남긴다.

## 7단계 — 웹 서버와 테이블 화면 (#7)

**따를 명세:** 1절(웹 단축기 흐름), 4절(단축·확장·오류), 5절(HTTP 경로·헤더·302), 6절(잘못된 입력과 없는 코드).

**HTTP 동작 테스트를 먼저 작성**

1. `tests/test_server.py`에서 로컬 테스트 서버를 시작하고 `GET /`, `POST /shorten`, `GET /<code>`, `GET /table`의 상태 코드와 결과를 확인하는 `ServerTests`를 작성한다.
2. 정상 단축 결과, 잘못된 URL의 폼 오류, 미등록 코드의 404, 정상 코드의 302 및 `Location`, `X-Forwarded-Proto`·`X-Forwarded-Host` 우선과 `Host` 대체 동작을 검증한다.
3. `/table`은 버킷 8개로 시작하며, 칸마다 연결 리스트를 화살표(→)로 잇고 노드마다 글자별 호너 계산 근거를 펼쳐 볼 수 있게(`<details>`) 표시하는지 검사한다.

**그 다음 서버 구현**

- `src/server.py`: `ShortenerHandler(BaseHTTPRequestHandler)`의 `do_GET()`과 `do_POST()`, HTML 렌더링 함수, `make_server(port=8000, shortener=None)`, 명령행 `main()`을 작성한다. `http.server`만 사용하며 기본 포트는 Makefile의 `make serve`와 동일하게 8000으로 한다.
- 링크의 외부 주소는 `X-Forwarded-Proto`와 `X-Forwarded-Host`를 우선하고, 없으면 `Host`를 사용한다. 단축 링크 이동은 HTTP 302로 응답한다.
- 테스트를 통과시킨 뒤 사용자가 Codespaces에서 포트를 Public으로 바꾸어 휴대폰 접근을 확인하고, 확인 후 서버를 끄고 포트를 Private으로 되돌린다.

## 과제 — 선형 탐지 테이블 (#8)

**따를 명세:** 3절(공통 해시·테이블 동작), 4절(테이블 선택 가능 단축기), 5절(선형 탐지 화면), 6절(기존 경계 사례), 7절(선형 탐지 규칙).

**테스트를 먼저 작성**

1. `tests/test_linear_probing.py`에 `HashTable`과 같은 공개 인터페이스에 대한 공통 테스트를 적용한다. 별도로 충돌 후 조회, 마지막 칸에서 0번 칸으로 순환, 덮어쓰기, 확장 후 재배치, `max_load=None`으로 가득 찬 테이블에 새 키를 넣을 때 오류로 끝나는 것, 없는 키 탐색이 빈 칸 또는 M칸 방문 뒤 끝나는 것을 테스트한다.
2. `tests/test_shortener.py`에 체이닝과 선형 탐지 선택 각각의 단축·확장·중복 URL 동작을 확인하는 케이스를 먼저 추가한다.
3. `tests/test_server.py`에 선형 탐지 테이블 화면과 방문 칸·호너 계산 근거 표시 테스트를 추가한다.
4. `tests/test_probe_experiment.py`에 두 방식에 같은 키와 같은 크기를 사용하고 적재율 0.1~0.9의 탐색 비용을 비교하는 결과 검증을 추가한다.

**그 다음 구현·측정**

- `src/linear_probing.py`: `LinearProbingTable(capacity=8, max_load=0.75)`를 만들고 `HashTable`과 같은 저장·조회 인터페이스를 제공한다. `h = (31*h + 글자코드) mod M`으로 시작 위치를 구하고, 충돌 시 `(i+1) mod M`으로 진행한다. 재해시, `max_load=None`에서의 가득 참 감지, 최대 M칸만 살피는 탐색을 구현한다. 실험과 화면 확인용으로 조회 시 방문 비교 수·칸 목록을 얻는 `get_with_probes(key) -> (value, probes)`를 추가한다.
- `src/shortener.py`: `URLShortener`가 테이블 종류를 선택해 URL→코드와 코드→URL 테이블을 모두 같은 종류로 생성하도록 확장한다. 코드 생성은 계속 일련번호 기반으로 유지한다.
- `src/server.py`: 선형 단축기 폼과 테이블 화면을 추가한다. SPEC 5절에 따라 경로는 `/linear`, `/linear/table`로 하고, 모든 화면 위에 "기본 홈 | 기본 해시 테이블 | 선형 탐지 홈 | 선형 탐지 테이블" 링크를 둔다. `/linear/table`은 칸마다 항목, 호너 계산 근거, 원래 해시 칸에서 실제 칸까지 들여다본 칸 목록을 보여 준다.
- `experiments/compare_experiment.py`: 칸 수 4093, `max_load=None`으로 체이닝과 선형 탐지에 같은 키를 같은 순서로 넣고, α=0.1~0.9에서 성공/실패 탐색의 평균 비교 수를 측정한다. 이론값은 체이닝 성공 1+α/2, 실패 α, 선형 탐지 성공 (1+1/(1-α))/2, 실패 (1+1/(1-α)²)/2이다. 결과는 `experiments/compare_results.csv`와 SVG 그래프로 저장하며, 체이닝 실험(α=0.25~4)과는 파일을 구분한다.
- 마지막에 공통 테스트와 `make test`, `make experiment`를 실행하고, SPEC과 이슈의 경로·실험 조건을 대조한다.
