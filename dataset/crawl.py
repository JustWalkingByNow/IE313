import requests
import pandas as pd
from bs4 import BeautifulSoup
from bs4 import NavigableString, Tag
from urllib.parse import urljoin
from urllib.parse import urlsplit

QUAN_LIST = [
    "1",
    "2",
    "3",
    "4",
    "5",
    "6",
    "7",
    "8",
    "9",
    "10",
    "11",
    "12",
    "binh-thanh",
    "binh-tan",
    "go-vap",
    "phu-nhuan",
    "tan-binh",
    "tan-phu",
    "thu-duc",
]

rooms = []
column_name = {
    'Đầy đủ nội thất' : 'furnished',
    'Có gác' : 'mezzanine',
    'Có kệ bếp' : 'kitchen_cabinet',
    'Có máy lạnh' : 'air_conditioner',
    'Có máy giặt' : 'washing_machine',
    'Có tủ lạnh' : 'refrigerator',
    'Có thang máy' : 'elevator',
    'Không chung chủ' : 'no_live_in_landlord',
    'Giờ giấc tự do' : 'no_curfew',
    'Có bảo vệ 24/24' : 'security_24_7',
    'Có hầm để xe' : 'underground_parking'
}

MAX_PAGE = 50

def read_page(url, district):
    global rooms
    response = requests.get(url, headers={
        "User-Agent": "Mozilla/5.0"
    })
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    
    room = {}
    for a in soup.select("h1.fs-4.fw-semibold.lh-sm.mb-25"):
        room["name"] = a.contents[0]
        print(a.contents[0])
        
    room["district"] = district

    for a in soup.select("span.text-green.fs-5.fw-bold"):
        s = a.contents[0]
        if 'triệu/tháng' in s:
            words = s.split(' ')
            val = float(words[0]) * 1_000_000
            val = int(val)
            room["price"] = val
        elif 'đồng/tháng' in s:
            words = s.split(' ')
            val = float(words[0]) * 1_000
            val = int(val)
            room["price"] = val

        b = a.parent
        c = b.select_one("sup")
        d = c.parent

        s = d.contents[0]
        words = s.split(' ')
        val = float(words[0])

        room["area"] = val

    for a in soup.select("table.table.table-borderless.align-middle.m-0"):
        for b in a.select("td.pb-1"):
            for c in b.select("time"):
                room["date"] = c.contents[0]

    room["url"] = url
    room["descripion"] = ""
    for name in column_name:
        room[column_name[name]] = None

    for a in soup.select(".border-bottom.pb-3.mb-4"):
        children = a.find_all(recursive=False)
        epic = children[0].contents[0]

        if epic == 'Thông tin mô tả':
            description = "\n".join(
                p.get_text(strip=True)
                for p in a.find_all("p")
            )
            room["descripion"] = description

        if epic == 'Nổi bật':
            for b in soup.select(".text-body.d-flex.pt-1.pb-1"):
                if b.contents[1] != None:
                    c = b.get_text().strip()
                    for d in b.select("i"):
                        e = d.get("class")
                        if 'green' in e:
                            room[column_name[c]] = True
                        else:
                            room[column_name[c]] = False

    rooms.append(room)

df = pd.read_csv("rental_rooms.csv")
rooms = df.to_dict(orient="records")

for q in QUAN_LIST:
    for page_num in range(MAX_PAGE):
        url = f'https://phongtro123.com/tinh-thanh/ho-chi-minh/quan-{q}?page={page_num  +1}'
        response = requests.get(url, headers={
            "User-Agent": "Mozilla/5.0"
        })
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        links = []

        total = len(soup.select("a.line-clamp-2"))
        cnt = 1

        max_page = 999
        for a in soup.select(".page-link"):
            if a.contents[0] == "»»":
                href = a.get("href")
                parts = urlsplit(href)
                parts = parts.query.split('=')
                parts = parts[1]
                max_page = int(parts)

        if page_num > max_page:
            break
        
        print(f"Reading page {page_num+1} of quan-{q} (Total = {total})")
        if q == '9' and page_num+1 <= 20:
            continue

        for a in soup.select("a.line-clamp-2"):
            print(f"[{cnt}/{total}]", end='')
            cnt += 1

            href = a.get("href")
            read_page(urljoin(url, href), q)

        df = pd.DataFrame(rooms)
        df.to_csv(
            "rental_rooms.csv",
            index=False,
            encoding="utf-8-sig"
        )
        