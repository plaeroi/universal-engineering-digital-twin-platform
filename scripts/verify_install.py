"""Install the built wheel into a fresh environment outside the repository."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import venv
from pathlib import Path


def main() -> None:
    repository = Path(__file__).resolve().parents[1]
    wheel = repository / "backend/dist/uedtp-0.1.0-py3-none-any.whl"
    wheelhouse = repository / ".build-tmp/wheelhouse"
    with tempfile.TemporaryDirectory(prefix="uedtp-isolated-") as directory:
        root = Path(directory)
        environment = root / "env"
        venv.create(environment, with_pip=True)
        executable = environment / (
            "Scripts/python.exe" if os.name == "nt" else "bin/python"
        )
        subprocess.run(
            [
                str(executable),
                "-m",
                "pip",
                "install",
                "--no-index",
                "--find-links",
                str(wheelhouse),
                str(wheel),
            ],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        probe = """import json, pathlib, uedtp
from fastapi.testclient import TestClient
from uedtp.api import create_app
from uedtp.models import get_model
from uedtp.estimation import kalman_step
assert uedtp.__version__ == "0.1.0"
assert len(get_model("oscillator").predict_state([1.,0.],1.)) == 2
assert kalman_step([0.],2.,[[1.]],1.,[[1.]],[2.],1.)["state"] == [1.5]
app=create_app(":memory:")
with TestClient(app) as client:
    assert client.get("/health").status_code == 200
    assert client.post("/twins",json={"name":"Installed wheel","model_id":"rc"}).status_code == 201
app.state.service.store.connection.close()
print(json.dumps({"status":"PASS","version":uedtp.__version__,"package_path":str(pathlib.Path(uedtp.__file__).resolve()),"isolated":True}))
"""
        result = subprocess.run(
            [str(executable), "-I", "-c", probe],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        report = json.loads(result.stdout.strip())
        assert str(repository).lower() not in report["package_path"].lower()
        report["package_path"] = "<venv>/site-packages/uedtp/__init__.py"
        (repository / "docs/installation-results.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
