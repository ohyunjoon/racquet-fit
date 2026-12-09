"""PyCharm 터미널: python -m pip install lxml"""
import json
import re
import time
from collections import deque
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit, urldefrag
from urllib.request import Request, urlopen

from lxml import html

START = "https://www.tennis-warehouse.com/Tennis_Racquets/catpage-RACQUET.html"
OUT = Path(__file__).resolve().parent
FIELDS = ("Head Size", "Length", "Strung Weight", "Unstrung Weight", "Balance",
          "Swingweight", "Stiffness", "Beam Width", "Composition", "Power Level",
          "Stroke Style", "Swing Speed", "Racquet Colors", "Grip Type",
          "String Pattern", "String Tension")
PRODUCT = re.compile(r"/descpage(?:RC|JR)[^-]*-([^/]+)\.html$", re.I)


def clean(value):
    return " ".join(value.split())


def fetch(url):
    for attempt in range(3):
        time.sleep(1.2 * (2 ** attempt))
        try:
            with urlopen(Request(url, headers={"User-Agent": "RacquetCatalog/1.0"}),
                         timeout=30) as response:
                return html.fromstring(response.read(), base_url=response.geturl())
        except HTTPError as exc:
            if exc.code not in (500, 502, 503, 504) or attempt == 2:
                raise
        except (TimeoutError, URLError):
            if attempt == 2:
                raise


def links(doc, url):
    products, categories = {}, set()
    main = doc.xpath('//main | //*[@id="category_wrap"]')
    area = main[0] if main else doc
    # 시작 페이지의 상단 메뉴에도 주니어/빈티지 전용 링크가 있다.
    anchors = doc.xpath('//a[@href]') if url == START else area.xpath('.//a[@href]')
    for anchor in anchors:
        target = urldefrag(urljoin(doc.base_url or url, anchor.get("href").strip()))[0]
        parts = urlsplit(target)
        if parts.hostname != urlsplit(START).hostname:
            continue
        path = parts.path.lower()
        match = PRODUCT.search(parts.path)
        if match:
            products[match[1].upper()] = target.split("?")[0]
            continue
        category = ("racquet" in path and
                    ("catpage-" in path or re.fullmatch(r"/[a-z]+racquets\.html", path)))
        next_page = ("next" in anchor.get("rel", "").lower().split()
                     or clean(anchor.text_content()).lower() in ("next", "next page", "next »"))
        if (category or next_page) and not any(x in path for x in
                ("usedracquet", "customization", "review", "demo", "pickleball", "badminton", "racquetball",
                 "bag", "grommet", "accessor", "stringing", "grip", "learning_center")):
            categories.add(target)
    return products, categories


def parse_product(doc, url):
    names = doc.xpath('//h1[@itemprop="name"] | //h1')
    if not names or not clean(names[0].text_content()):
        raise ValueError("상품명 확인 실패")
    name = clean(names[0].text_content())
    specs = {}
    sections = doc.xpath('//*[@id="product_specs"]')
    if sections:
        for row in sections[0].xpath('.//tr[not(ancestor::tr)]'):
            cells = row.xpath('./th | ./td')
            if not cells:
                continue
            if len(cells) > 1:
                label = cells[0].text_content()
                value = " ".join(t for c in cells[1:] for t in c.itertext())
            else:
                content = " ".join(cells[0].itertext())
                label, sep, value = content.partition(":")
                if not sep:
                    continue
            label = clean(label).rstrip(":").strip()
            if label:
                specs[label] = clean(value)
    year = specs.get("Release Year", "")
    model_year = re.search(r"\b(?:19|20)\d{2}\b", name)
    return {"라켓이름": name, "출시년도": year,
            "모델연도": model_year[0] if model_year else "",
            "상품URL": url, "스펙": specs}


def save(filename, data):
    path = OUT / filename
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def main():
    queue, seen, products, errors = deque([START]), set(), {}, []
    while queue:
        url = queue.popleft()
        if url.lower() in seen:
            continue
        seen.add(url.lower())
        print("목록", url, flush=True)
        try:
            found, categories = links(fetch(url), url)
            products.update(found)
            queue.extend(sorted(categories))
        except (OSError, ValueError) as exc:
            errors.append({"목록URL": url, "오류": str(exc)})
    records = []
    keys = dict.fromkeys(FIELDS, "")
    for index, (code, url) in enumerate(sorted(products.items()), 1):
        print(f"[{index}/{len(products)}] {code}", flush=True)
        try:
            record = parse_product(fetch(url), url)
            if not record["스펙"]:
                errors.append({"상품URL": url, "확인필요": "스펙 표가 없거나 형식이 다름"})
            keys.update(dict.fromkeys(record["스펙"], ""))
            records.append(record)
        except (OSError, ValueError) as exc:
            errors.append({"상품URL": url, "오류": str(exc)})
    for record in records:
        record["스펙"] = {**keys, **record["스펙"]}
    if not records:
        errors.append({"오류": "수집된 상품이 없어 결과 파일을 갱신하지 않았습니다."})
    else:
        save("tennis_racquets.json", records)
    save("crawl_issues.json", errors)
    print(f"발견 {len(products)}개 / 저장 {len(records)}개 / 확인 필요 {len(errors)}건")
    print("저장 폴더:", OUT)


if __name__ == "__main__":
    main()
