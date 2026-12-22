"""Diyanet'in resmî vakit tablolarını indirir: diyanet/<şehir>.json.

Yılda bir (Aralık sonunda) depo kökünden çalıştır:  python tools/diyanet_guncelle.py
(yaklaşık 10 dakika). Sonra diyanet/ klasörünü commit edip gönder.

Şehir eşleşmeleri tools/diyanet_ilceler.json içinde: vakit.eu şehir kimliği ->
namazvakitleri.diyanet.gov.tr ilçe kimliği. Yeni şehir: oraya ekle ve
index.html'de o şehre  official: 1  yaz.

İndirilemeyen ya da eski tabloyla uyuşmayan şehrin dosyasına dokunulmaz;
sonda listelenir. O günler için sayfa kendi hesabını kullanır.
"""
import html, json, os, re, statistics, sys, time, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "diyanet")
MONTHS = {m: i + 1 for i, m in enumerate(
    "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split())}


def fetch(district):
    url = "https://namazvakitleri.diyanet.gov.tr/tr-TR/%d/x" % district
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(4):
        try:
            page = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
            break
        except OSError:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    days = {}
    for row in re.findall(r"<tr.*?</tr>", page, re.S):
        c = [html.unescape(re.sub("<[^>]+>", "", x)).strip()
             for x in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(c) != 8 or not all(re.match(r"^\d\d:\d\d$", x) for x in c[2:]):
            continue
        d, m, y = c[0].split()[:3]
        days["%s%02d%02d" % (y, MONTHS[m], int(d))] = " ".join(c[2:])
    return days


def noon_shift(old, new):
    """Aynı ay-günlerde öğle vakti farkının ortancası (dk); yanlış yer ya da saat dilimini yakalar."""
    by_day = {k[4:]: v for k, v in old.items()}
    diff = []
    for k, v in new.items():
        if k[4:] in by_day:
            a, b = v.split()[2], by_day[k[4:]].split()[2]
            diff.append(abs(int(a[:2]) * 60 + int(a[3:]) - int(b[:2]) * 60 - int(b[3:])))
    return statistics.median(diff) if diff else 0


with open(os.path.join(HERE, "diyanet_ilceler.json"), encoding="utf-8") as f:
    cities = json.load(f)
os.makedirs(OUT, exist_ok=True)
failed = []
for city, district in cities.items():
    try:
        new = fetch(district)
        assert len(new) >= 300, "yalnız %d gün geldi" % len(new)
        path = os.path.join(OUT, city + ".json")
        days = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                days = json.load(f)
        shift = noon_shift(days, new)
        assert shift <= 8, "öğle vakti eski tablodan %d dk farklı" % shift
        days.update(new)
        keep = "%d0101" % time.localtime().tm_year  # geçmiş yılları at
        days = {k: v for k, v in sorted(days.items()) if k >= keep}
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(days, f, separators=(",", ":"))
        print(city, len(days), min(days), max(days), flush=True)
    except Exception as e:
        failed.append("%s: %s" % (city, e))
        print("HATA", failed[-1], flush=True)
    time.sleep(0.8)
print("\n%d şehir, %d hata" % (len(cities), len(failed)))
for line in failed:
    print("  " + line)
