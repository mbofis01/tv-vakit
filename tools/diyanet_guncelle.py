"""Diyanet'in resmî vakit tablolarını indirir: diyanet/<şehir>.json.

Yılda bir (Aralık sonunda) depo kökünden çalıştır:  python tools/diyanet_guncelle.py
Sonra diyanet/ klasörünü commit edip gönder. Yeni şehir: CITIES'e ekle ve
index.html'de o şehre  official: 1  yaz.
"""
import html, json, os, re, sys, time, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
# vakit.eu şehir kimliği -> namazvakitleri.diyanet.gov.tr ilçe kimliği
CITIES = {
    "brussel": 11915, "antwerpen": 11914, "gent": 11916, "charleroi": 11895,
    "liege": 11917, "brugge": 11891, "namur": 11889, "leuven": 11706,
}
MONTHS = {m: i + 1 for i, m in enumerate(
    "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split())}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "diyanet")


def fetch(district):
    url = "https://namazvakitleri.diyanet.gov.tr/tr-TR/%d/x" % district
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    page = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
    days = {}
    for row in re.findall(r"<tr.*?</tr>", page, re.S):
        c = [html.unescape(re.sub("<[^>]+>", "", x)).strip()
             for x in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(c) != 8:
            continue
        d, m, y = c[0].split()[:3]
        t = c[2:]
        assert all(re.match(r"^\d\d:\d\d$", x) for x in t), c
        days["%s%02d%02d" % (y, MONTHS[m], int(d))] = " ".join(t)
    return days


os.makedirs(OUT, exist_ok=True)
for city, district in CITIES.items():
    new = fetch(district)
    assert len(new) >= 300, "%s: yalnız %d gün geldi" % (city, len(new))
    path = os.path.join(OUT, city + ".json")
    days = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            days = json.load(f)
    days.update(new)
    keep = "%d0101" % (time.localtime().tm_year)  # geçmiş yılları at
    days = {k: v for k, v in sorted(days.items()) if k >= keep}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(days, f, separators=(",", ":"))
    print(city, len(days), min(days), max(days))
    time.sleep(1)
