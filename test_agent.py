from agent import run_agent, SAMPLE
def test_sample():
    d = run_agent(SAMPLE)
    assert d["ok"] and d["summary"]["items"] == 8
    assert d["summary"]["value_at_risk"] > 0
    assert len(d["trace"]) >= 6
    assert "PROMO KILAT" in d["promo_text"]
    # sorted by waste value desc
    vals = [r["risk"]["waste_value"] for r in d["results"]]
    assert vals == sorted(vals, reverse=True)
def test_expired_and_empty():
    d = run_agent("Susu basi, 5, pcs, 0, 10000, 1")
    assert d["results"][0]["risk"]["level"] == "KEDALUWARSA"
    assert not run_agent("")["ok"]
if __name__ == "__main__":
    test_sample(); test_expired_and_empty(); print("ALL TESTS PASS")
