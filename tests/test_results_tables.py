from src import results_tables as rt


def test_format_and_markers():
    assert rt.f(-0.1234, sign=True) == "−0.123"
    assert rt.f(float("nan")) == "n/a"
    assert rt.ci({"est": 0.05, "lo": -0.1, "hi": 0.2}) == "+0.050 (−0.100 to 0.200)"


def test_build_limit_runs_on_committed_results():
    block = rt.build(limit=1)
    assert block.startswith(rt.START) and block.rstrip().endswith(rt.END)
    assert "Lazarus" in block and "| X |" not in block


def test_main_replaces_block(tmp_path):
    p = tmp_path / "r.md"
    p.write_text(f"head\n\n{rt.START}\nOLDBLOCK\n{rt.END}\ntail\n")
    rt.main(["--out", str(p)])
    t = p.read_text()
    assert "OLDBLOCK" not in t and t.startswith("head") and t.rstrip().endswith("tail") and t.count(rt.START) == 1
