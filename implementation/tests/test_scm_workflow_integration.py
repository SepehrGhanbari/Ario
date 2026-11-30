"""Exercise the actual SCM CLI in the merged-in Planner tree, isolated module imports."""
from pathlib import Path
import subprocess
import sys


def test_scm_native_cli_and_revision_suite():
    root=Path(__file__).resolve().parents[2]
    lab=root/"research/issue208-finite-scm-v0.6"
    run=subprocess.run([sys.executable,"-B","-m","unittest",
                        "test_planner_scm_route","test_planner_scm_revision","test_scm_native_workflow"],
                       cwd=lab,capture_output=True,text=True,encoding="utf-8",timeout=180)
    assert run.returncode==0,run.stdout+run.stderr
