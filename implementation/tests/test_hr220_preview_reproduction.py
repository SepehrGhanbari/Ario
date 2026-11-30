"""Exercise the additive HR-220 preview through normal implementation CI."""
from pathlib import Path
import subprocess
import sys


def test_hr220_preview_suite():
    directory = Path(__file__).resolve().parents[2] / "research/human_revision_v02_20261122"
    result = subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", "test_preview.py"],
                            cwd=directory, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Ran 12 tests" in result.stderr
