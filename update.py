"""ดึงราคาการ์ด One Piece ทุกชุดจาก TCGCSV วันละครั้ง แล้วเขียนลงโฟลเดอร์ data/
ชุดใหม่จะถูกเพิ่มเองเมื่อต้นทางเริ่มมีราคา ใช้ Python ล้วน ไม่ต้องติดตั้งอะไรเพิ่ม"""
import datetime as dt, json, os, pathlib, re, time, urllib.request
BASE = os.environ.get("TCGCSV", "https://tcgcsv.com")
CAT, KEEP, ROOT = 68, 120, pathlib.Path(__file__).parent / "data"

SEED = r"""{"rate":33.85,"days":["2026-12-07"],"sets":[{"id":"OP18","gid":24833,"n":"The Dominance of God","out":"2026-11-20","h":[["2026-11-21",4703],["2026-11-28",7378],["2026-12-05",6869],["2026-12-12",6504],["2026-12-14",6299]]},{"id":"EB05","gid":24820,"n":"Heroines Edition Vol. 2","out":"2026-10-30","h":[["2026-10-31",5374],["2026-11-07",7312],["2026-11-14",7086],["2026-11-21",6687],["2026-11-28",6170],["2026-12-05",6350],["2026-12-12",6275],["2026-12-14",6241]]},{"id":"OP17","gid":24736,"n":"The World's Strongest Warriors","out":"2026-08-28","h":[["2026-11-14",13843],["2026-11-21",13457],["2026-11-28",12972],["2026-12-05",12544],["2026-12-12",12444],["2026-12-14",12423]]}],"releases":[{"d":"2026-12-18","id":"ST-37","n":"The Desert Princess and the Pirates","t":"Starter Deck"},{"d":"2026-12-18","id":"ST-38","n":"Baroque Works","t":"Starter Deck"},{"d":"2027-01-29","id":"EB-06","n":"East Blue","t":"Extra Booster"},{"d":"2027-03-05","id":"OP-19","n":"Come In, World","t":"Booster Pack"},{"d":"2027-04-23","id":"PEB-01","n":"The Drawing of Your Dreams","t":"Premium Extra Booster"}],"extra":[{"id":"x15078","num":"OP15-078","n":"Mamaragan","r":"","m":29.12,"l":null},{"id":"x05077","num":"OP05-077","n":"Gamma Knife","r":"","m":0.26,"l":null}]}"""
SEED_P = """712904|5.86|
712116|15.96|
705923|13.03|
736391|18.07|
733015|13.04|
734011|28.68|
735161|7.47|
731747|62.01|
"""

def get(path, tries=3):
    for n in range(tries):
        try:
            q = urllib.request.Request(BASE + path, headers={"User-Agent": "OPCardPrices/1.0.0"})
            with urllib.request.urlopen(q, timeout=40) as r:
                time.sleep(0.15)
                return r.read().decode("utf-8")
        except Exception:
            if n == tries - 1: raise
            time.sleep(5 * (n + 1))

results = lambda path: json.loads(get(path))["results"]
clean = lambda v: re.sub(r"[|\r\n]+", " ", str(v or "")).strip()
num = lambda v: "" if v is None else f"{v:g}" if v < 1e5 else str(v)

def main():
    day = dt.datetime.fromisoformat(get("/last-updated.txt").strip().replace("Z", "+00:00").replace("+0000", "+00:00")).date().isoformat()
    if not (ROOT / "index.json").exists():
        (ROOT / "p").mkdir(parents=True, exist_ok=True)
        (ROOT / "p" / "2026-12-07.txt").write_text(SEED_P, "utf-8")
        (ROOT / "index.json").write_text(SEED, "utf-8")
    ix = json.loads((ROOT / "index.json").read_text("utf-8"))
    if day in ix["days"]: return print("ราคาวันที่", day, "มีแล้ว")
    known, lines, seen = {s["gid"]: s for s in ix["sets"]}, [], set()
    for g in results(f"/tcgplayer/{CAT}/groups"):
        gid, sid = g["groupId"], re.sub(r"[^A-Z0-9]", "", (g["abbreviation"] or "").upper()) or f"G{g['groupId']}"
        if gid in known: sid = known[gid]["id"]
        elif sid in seen or any(s["id"] == sid for s in ix["sets"]): sid += f"G{gid}"
        price = {}
        for p in results(f"/tcgplayer/{CAT}/{gid}/prices"):
            old = price.get(p["productId"])
            if old is None or (old["marketPrice"] is None and p["marketPrice"] is not None): price[p["productId"]] = p
        if not any(p["marketPrice"] for p in price.values()): continue
        cards = []
        for c in results(f"/tcgplayer/{CAT}/{gid}/products"):
            x = {e["name"]: e["value"] for e in c.get("extendedData", [])}
            cards.append("|".join([str(c["productId"]), clean(x.get("Number")), clean(c["name"]), clean(x.get("Rarity"))]))
        (ROOT / "c").mkdir(parents=True, exist_ok=True)
        (ROOT / "c" / f"{sid}.txt").write_text("\n".join(cards) + "\n", "utf-8")
        lines += [f"{i}|{num(p['marketPrice'])}|{num(p['lowPrice'])}" for i, p in price.items()]
        seen.add(sid)
        if gid not in known:
            ix["sets"].append(dict(id=sid, gid=gid, n=clean(g["name"].split(": ", 1)[-1]), out=g["publishedOn"][:10], h=[]))
            print("ชุดใหม่", sid)
    if not lines: raise SystemExit("ไม่ได้ราคาเลย ไม่เขียนทับของเดิม")
    (ROOT / "p").mkdir(parents=True, exist_ok=True)
    (ROOT / "p" / f"{day}.txt").write_text("\n".join(lines) + "\n", "utf-8")
    ix["days"] = sorted(ix["days"] + [day])
    for d in ix["days"][:-KEEP]: (ROOT / "p" / f"{d}.txt").unlink(missing_ok=True)
    ix["days"] = ix["days"][-KEEP:]
    (ROOT / "index.json").write_text(json.dumps(ix, ensure_ascii=False, indent=1), "utf-8")
    print("เก็บราคา", day, len(lines), "รายการ", len(seen), "ชุด")

if __name__ == "__main__": main()
