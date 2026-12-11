import json

import clipper.ci as ci


def test_ci_success(tmp_path, monkeypatch, capsys):
    ev = tmp_path / "ev.json"
    ev.write_text(json.dumps({"inputs": {"url": "https://youtu.be/x", "clips": "0:10-0:20 A; 1:00-1:30"}}))
    seen = {}

    def fake(url, clips, **kw):
        seen["n"] = len(clips)
        return {"drive": {"folder_link": "https://drive/f", "files": [{"name": "a"}, {"name": "b"}]}}

    monkeypatch.setattr(ci, "run_job", fake)
    assert ci.main(str(ev)) == 0
    out = capsys.readouterr().out
    assert seen["n"] == 2
    assert '::notice title=Resultado::{"folder_link": "https://drive/f", "count": 2}' in out


def test_ci_error(tmp_path, capsys):
    ev = tmp_path / "ev.json"
    ev.write_text(json.dumps({"inputs": {"url": "x", "clips": "2:00-1:00"}}))
    assert ci.main(str(ev)) == 1
    assert "::error title=Clipeador::" in capsys.readouterr().out
