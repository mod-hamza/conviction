"""The automatic deployment may only ever touch the Python dashboard, never the public 3D site."""
import re
from pathlib import Path

SCRIPT = (Path(__file__).parents[1] / "deploy" / "cd.sh").read_text(encoding="utf-8")


def test_automatic_deployment_leaves_the_3d_site_alone():
    assert re.findall(r"^NAME=(.*)$", SCRIPT, re.M) == ["conviction-web"]
    assert "conviction-3d" not in SCRIPT and "caddy" not in SCRIPT.lower()
    containers = re.findall(r"docker (?:rm -f|run -d --name|stop|restart|kill|exec) (\S+)", SCRIPT)
    assert containers and set(containers) == {'"$NAME"'}
