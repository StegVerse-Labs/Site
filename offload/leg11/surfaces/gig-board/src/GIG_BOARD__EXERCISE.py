"""Gig Board exercise — the full gig cycle against a scratch board.

post -> claim -> discharge (with the claimant's checkout only)
post -> claim -> return -> claim again -> discharge
refusals: double claim, discharge by a non-claimant, duplicate post
"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gig_board import GigBoard

ROOT = "/tmp/gig-board-exercise"
shutil.rmtree(ROOT, ignore_errors=True)
b = GigBoard(ROOT)
passed = failed = 0


def check(name, cond):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        print("FAIL:", name)


COMP = "Library three-way (creator / host / rails); rate set at claim."
r = b.post("A1", "GIG-001", "EcosystemKV", "Starter wardrobe pack",
           "Twelve 2D clothing items for the base avatar.",
           "Any designer, human or lane", "Asset pack filed + store intake receipt",
           COMP)
check("post opens gig", r.get("status") == "OPEN")
r = b.post("A2", "GIG-001", "EcosystemKV", "dup", "dup", "any", "x", COMP)
check("duplicate post refused", r.get("refused") == "gig_exists")
r = b.claim("A3", "GIG-001", "designer-lane")
check("claim takes it", r.get("claimed") == "GIG-001")
r = b.claim("A4", "GIG-001", "someone-else")
check("double claim refused", r.get("refused") == "not_open")
r = b.discharge("A5", "GIG-001", "someone-else", "evidence")
check("non-claimant discharge refused", r.get("refused") == "not_the_claimant")
r = b.discharge("A6", "GIG-001", "designer-lane", "Drive id + MD5 readback")
check("claimant discharge settles", r.get("discharged") == "GIG-001")
check("state discharged", b.state("GIG-001")["status"] == "DISCHARGED")

b.post("B1", "GIG-002", "EcosystemKV", "First activities pack",
       "Five avatar activities.", "Any designer, human or lane",
       "Asset pack filed + store intake receipt", COMP)
b.claim("B2", "GIG-002", "lane-x")
r = b.give_back("B3", "GIG-002", "lane-x", "beyond my surfaces")
check("return reopens", r.get("status") == "OPEN")
check("holder discharged, work stands", b.state("GIG-002")["claimant"] is None)
r = b.claim("B4", "GIG-002", "lane-y")
check("reclaim after return", r.get("claimant") == "lane-y")
r = b.discharge("B5", "GIG-002", "lane-y", "filing readback")
check("second claimant discharges", r.get("discharged") == "GIG-002")

r = b.claim("C1", "GIG-404", "lane-z")
check("unknown gig refused", r.get("refused") == "unknown_gig")

b.post("D1", "GIG-003", "EcosystemKV", "Gate gig", "First in a chain.",
       "Any lane", "Evidence filed", COMP)
b.post("D2", "GIG-004", "EcosystemKV", "Gated gig", "Second in a chain.",
       "Any lane", "Evidence filed", COMP, gated_on="GIG-003")
check("gated gig reads GATED", b.state("GIG-004")["status"] == "GATED")
r = b.claim("D3", "GIG-004", "lane-q")
check("claim while gated refused", r.get("refused") == "gated")
b.claim("D4", "GIG-003", "lane-q")
r = b.amend("D4a", "GIG-003", "EcosystemKV",
            eligibility="Any lane, widened")
check("poster amendment lands",
      b.state("GIG-003")["eligibility"] == "Any lane, widened")
r = b.amend("D4b", "GIG-003", "stranger", eligibility="Hijacked")
check("non-poster amendment refused", r.get("refused") == "not_the_poster")
check("terms unmoved by the refusal",
      b.state("GIG-003")["eligibility"] == "Any lane, widened")
b.discharge("D5", "GIG-003", "lane-q", "evidence")
r = b.amend("D5a", "GIG-003", "EcosystemKV", detail="Too late")
check("settled gig refuses amendment",
      r.get("refused") == "already_settled")
check("gate releases on discharge", b.state("GIG-004")["status"] == "OPEN")
b.claim("D6", "GIG-004", "lane-q")
b.discharge("D7", "GIG-004", "lane-q", "evidence")
check("released gig discharges", b.state("GIG-004")["status"] == "DISCHARGED")

rep = b.replay()
check("replay MATCH", rep["verdict"] == "MATCH")
gigs = b.gigs()
check("four gigs on the board", len(gigs) == 4)
check("all discharged", all(g["status"] == "DISCHARGED" for g in gigs.values()))

print(f"GIG BOARD EXERCISE: {passed}/{passed + failed}")
sys.exit(1 if failed else 0)
