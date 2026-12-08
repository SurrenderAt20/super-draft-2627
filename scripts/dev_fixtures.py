"""Dev-only fixtures for the break-ui toggle (?data=worst / ?data=preseason on localhost).

Reads the real docs/data/current.json and gameweeks/, and writes two datasets shaped exactly like them:

  docs/data/_dev/worst/      late season (37 rounds played) with the worst realistic values:
                             long and duplicate manager names, 20-character team names (FPL's limit),
                             3-digit scores, 4-digit season totals, three-way ties, long injury news,
                             a player passed through eight managers, counts of exactly 1, 0/0 claims.
  docs/data/_dev/preseason/  before round 1: nothing played, every list empty or zero.

docs/data/_dev/ is git-ignored, so none of it reaches GitHub Pages. Run: python scripts/dev_fixtures.py
"""
import copy
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data"
OUT = DATA / "_dev"


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def save(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


REAL = load(DATA / "current.json")
GWS = {g["gw"]: load(DATA / "gameweeks" / f"gw{g['gw']:02d}.json") for g in REAL["gameweeks"]}

# ------------------------------------------------------------------ worst case

# FPL Draft: "manager" is player_first_name (may hold middle names: "Kasper Erik" is real), no limit found;
# "team" is entry_name, 20 characters max in FPL.
NAMES = {
    "1850": ("Carl-Christian Valdemar", "Ballon D'orgu"),        # double first name + middle name
    "33708": ("Bo", "Szoboszlaisupporters"),                      # 2 letters; 20 chars with no break
    "50414": ("Kasper", "Marcunha ACF"),                          # same first name as 205703
    "205703": ("Kasper", "Team Name"),                            # FPL's default team name
    "239612": ("Niklas", "Vi Er Røde Vi Er Hvi"),                 # exactly 20 chars
    "243916": ("Ludvig", "2023-vinderen"),
    "263989": ("Mads-Emil", "De Hviie Viiundere"),
    "265639": ("Lasse", "Doku ment"),
    "274299": ("Jørgen Østergård", "Team Gitte"),                 # diacritics, two names
    "294024": ("Oskar", "Hull in one"),
}
LAST = 37          # rounds played
SCALE = LAST / REAL["latest_gw"]


def worst():
    D = copy.deepcopy(REAL)
    for le, (m, t) in NAMES.items():
        D["managers"][le].update(manager=m, team=t)
    ids = [int(le) for le in D["managers"]]

    # 37 rounds: clone the real snapshots in a cycle, renumbered
    snaps = {}
    for gw in range(1, LAST + 1):
        s = copy.deepcopy(GWS[(gw - 1) % len(GWS) + 1])
        s["gw"] = gw
        s["final"] = gw < LAST
        for m in s["matches"]:
            m["event"] = gw
        snaps[gw] = s
    last = snaps[LAST]
    last["final_at"] = "2027-05-27T18:00:00Z"
    # a 3-digit haul against a near-zero round in the latest round
    m0 = last["matches"][0]
    m0["pa"], m0["pb"] = 108, 9
    last["teams"][str(m0["a"])]["score"] = 108
    last["teams"][str(m0["b"])]["score"] = 9
    lo = [m0["b"], ids[3], ids[6]]
    last["awards"]["top_score"] = {"le": [m0["a"]], "value": 108}
    last["awards"]["low_score"] = {"le": lo, "value": 9}                       # three-way tie
    last["awards"]["biggest_win"] = {"matches": [m0], "value": 99}
    last["awards"]["best_player"].update(name="Alexander-Arnold", club="LIV", pos="DEF", pts=24)
    xi = last["teams"][str(m0["a"])]["xi"]
    xi[0].update(name="Alexander-Arnold", club="LIV", pos="DEF", pts=24)
    xi[1].update(name="Fernandez-Pardo", club="CHE", pts=-2)                    # negative points happen (red card, own goal)
    D["gameweeks"] = [{"gw": g, "final": g < LAST} for g in range(1, LAST + 1)]
    D["latest_gw"] = LAST
    D["game"].update(current=LAST, next=LAST + 1, next_trades="2027-05-21T11:00:00Z", next_waivers="2027-05-22T11:00:00Z",
                     next_deadline="2027-05-23T13:30:00Z", next_kickoff="2027-05-23T15:00:00Z")
    D["next_round"]["gw"] = LAST + 1
    for m in D["next_round"]["matches"]:
        m["event"] = LAST + 1
    D["forecast"]["next_gw"] = LAST + 1

    # late-season totals: 4 digits
    for s in D["standings"]:
        s["w"], s["d"], s["l"] = round(s["w"] * SCALE), round(s["d"] * SCALE), 0
        s["l"] = LAST - s["w"] - s["d"]
        s["pf"], s["pa"] = round(s["pf"] * SCALE), round(s["pa"] * SCALE)
        s["pts"] = 3 * s["w"] + s["d"]
    D["standings"].sort(key=lambda s: (-s["pts"], -s["pf"]))
    for i, s in enumerate(D["standings"]):
        s["rank"] = i + 1
    D["standings"][1]["form"] = ["D", "W", "W", "L", "D"]
    for p in D["points_table"]:
        p["by_gw"] = [p["by_gw"][(g - 1) % len(p["by_gw"])] for g in range(1, LAST + 1)]
        p["by_gw"][-1] = snaps[LAST]["teams"][str(p["le"])]["score"]
        p["total"] = sum(p["by_gw"])
        p["avg"] = round(p["total"] / LAST, 1)
        p["best"], p["worst"], p["recent"] = max(p["by_gw"]), min(p["by_gw"]), sum(p["by_gw"][-4:])
    D["points_table"].sort(key=lambda p: -p["total"])
    for r in D["luck"]:
        r["w"], r["d"], r["l"] = round(r["w"] * SCALE), round(r["d"] * SCALE), round(r["l"] * SCALE)
        r["xpts"], r["pts"] = round(r["xpts"] * SCALE, 2), round(r["pts"] * SCALE)
        r["luck"] = round(r["pts"] - r["xpts"], 2)

    # records and honours
    D["records"]["high_score"] = {"gw": LAST, "le": m0["a"], "value": 108}
    D["records"]["low_score"] = {"gw": LAST, "le": m0["b"], "value": 9}
    D["records"]["biggest_win"] = dict(m0, value=99)
    D["honours"][str(ids[0])]["top_score"] = 12
    st = D["streaks"]
    st[str(ids[0])]["current"] = {"kind": "W", "n": 1}
    st[str(ids[1])]["current"] = {"kind": "D", "n": 1}
    st[str(ids[2])]["current"] = {"kind": "L", "n": 11}
    st[str(ids[3])]["best_win"] = 11

    # best round: ties, a double round
    br = D["best_round"]
    br["by_gw"] = [dict(br["by_gw"][(g - 1) % len(br["by_gw"])], gw=g) for g in range(1, LAST + 1)]
    br["by_gw"][-1] = {"gw": LAST, "score": 108, "winners": [m0["a"]], "double": False}
    br["by_gw"][20] = {"gw": 21, "score": 81, "winners": [ids[1], ids[4], ids[7]], "double": True}
    j = next(i for i, r in enumerate(br["standings"]) if r["le"] == m0["a"])
    br["standings"][0]["le"], br["standings"][j]["le"] = m0["a"], br["standings"][0]["le"]
    br["standings"][0].update(best=108, best_gw=LAST, gw_wins=6)

    # bundpokal: a finished block won three ways, a live block
    for b in D["blocks"]:
        if b["id"] in (2, 3, 4, 5):
            b["status"], b["final"], b["played"] = "finished", True, list(range(b["from"], b["to"] + 1))
            grp = ids[5:10] if b["id"] != 2 else [int(x) for x in b["group_ranks"]]
            b["group"] = grp
            b["standings"] = [{"le": le, "total": 300 + (i * 7) % 40, "by_gw": {str(g): 50 for g in b["played"]}} for i, le in enumerate(grp)]
            b["standings"].sort(key=lambda r: -r["total"])
            b["winners"] = [b["standings"][0]["le"]]
        if b["id"] == 3:
            for r in b["standings"][:3]:
                r["total"] = 344
            b["winners"] = [r["le"] for r in b["standings"][:3]]
        if b["id"] == 6:
            b["status"], b["played"] = "live", list(range(33, LAST + 1))
            b["group"] = ids[:5]
            b["group_ranks"] = {str(le): 6 + i for i, le in enumerate(ids[:5])}
            b["standings"] = [{"le": le, "total": t, "by_gw": {str(g): t // 5 for g in b["played"]}} for le, t in zip(ids[:5], [251, 251, 199, 64, 0])]
    D["forecast"]["trophy"] = {"block": 6, "from": 33, "to": 38, "p_win": {str(le): p for le, p in zip(ids[:5], [0.501, 0.499, 0.0, 0.0, 0.0])}}

    # waivers and transfers
    w = D["waivers"][-1]
    w.update(pts=0, share=0, claims_won=0, claims_lost=0, free_agents=0)
    D["waivers"][0].update(claims_won=112, claims_lost=1284)
    mm = D["most_moved"]
    chain = []
    for i, le in enumerate(ids[:8]):
        chain += [{"gw": 2 + i * 4, "type": "in", "le": le, "kind": "waiver" if i % 2 else "free"}, {"gw": 4 + i * 4, "type": "out", "le": le}]
    mm[1].update(name="Alexander-Arnold", club="LIV", pos="DEF", history=chain[:-1], ins=8, outs=7, moves=15, managers=8, owner=ids[7])
    mm[2].update(owner=None)
    for p in D["best_pickups"][:3]:
        p["name"] = ["Fernandez-Pardo", "Mamardashvili", "Gyökeres"][D["best_pickups"].index(p)]

    # injuries: long, real-shaped FPL news
    inj = D["injuries"]
    inj["rounds"] = list(range(1, LAST + 1))
    t0 = inj["table"][0]
    t0["players"][0]["now"] = {"status": "u", "news": "Has joined up with Côte d'Ivoire squad for the Africa Cup of Nations - Expected back 19 Jan"}
    t0["players"][1]["now"] = {"status": "d", "news": "Hamstring injury - 75% chance of playing"}
    t0["players"][1]["gws"] = list(range(4, 30))
    t0["players"][1]["out"] = 26
    t0["out"], t0["injured"] = 61, 54
    return D, snaps


# ------------------------------------------------------------------ before the season

def preseason():
    D = copy.deepcopy(REAL)
    ids = [int(le) for le in D["managers"]]
    D["gameweeks"], D["latest_gw"], D["live"] = [], None, None
    D["game"].update(current=0, current_finished=False, next=1, waivers_processed=False,
                     next_trades=None, next_waivers="2027-08-13T11:00:00Z", next_deadline="2027-08-14T10:00:00Z", next_kickoff="2027-08-14T11:30:00Z")
    D["next_round"]["gw"] = 1
    for m in D["next_round"]["matches"]:
        m["event"] = 1
    D["forecast"]["next_gw"] = 1
    D["forecast"]["calibration"] = {"sd": D["forecast"]["calibration"].get("sd", 12), "rounds": [], "fav_n": 0, "fav_won": 0}
    D["standings"] = [{"le": le, "rank": i + 1, "last_rank": None, "w": 0, "d": 0, "l": 0, "pf": 0, "pa": 0, "pts": 0, "form": []} for i, le in enumerate(ids)]
    D["points_table"] = [{"le": le, "total": 0, "avg": 0, "best": 0, "worst": 0, "recent": 0, "by_gw": []} for le in ids]
    D["luck"] = [{"le": le, "w": 0, "d": 0, "l": 0, "xpts": 0, "pts": 0, "luck": 0, "series": []} for le in ids]
    D["streaks"] = {str(le): {"current": {"kind": None, "n": 0}, "best_win": 0, "worst_loss": 0} for le in ids}
    D["h2h"] = {str(a): {str(b): {"w": 0, "d": 0, "l": 0, "pf": 0, "pa": 0} for b in ids} for a in ids}
    D["schedule_swap"] = {str(a): {str(b): 0 for b in ids} for a in ids}
    D["bench"] = [{"le": le, "total": 0, "worst_gw": None, "worst": 0} for le in ids]
    D["waivers"] = [{"le": le, "pts": 0, "share": 0, "claims_won": 0, "claims_lost": 0, "free_agents": 0} for le in ids]
    D["best_pickups"], D["most_moved"], D["records"], D["honours"] = [], [], {}, {}
    D["injuries"] = {"rounds": [], "table": []}
    D["best_round"] = {"by_gw": [], "standings": []}
    for b in D["blocks"]:
        b.update(status="upcoming", played=[], winners=[], final=False, standings=[])
        b.pop("group_ranks", None)
        if b["rule"] == "all":
            b.update(status="live", standings=[{"le": le, "total": 0, "by_gw": {}} for le in ids])
    D["forecast"]["trophy"] = None
    cup = D["tournament"]["cup"]
    for m in cup["qualifier"]["matches"]:
        m["a"]["score"] = m["b"]["score"] = None
        m.pop("winner", None)
    return D


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    D, snaps = worst()
    save(OUT / "worst" / "current.json", D)
    for gw, s in snaps.items():
        save(OUT / "worst" / "gameweeks" / f"gw{gw:02d}.json", s)
    save(OUT / "preseason" / "current.json", preseason())
    print(f"wrote {OUT.relative_to(ROOT)}: worst ({len(snaps)} rounds), preseason")


if __name__ == "__main__":
    main()
