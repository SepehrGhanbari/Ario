"""Run the offline destination and witness processes against disposable SQLite databases."""
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Unix-socket research harness")
def test_choice_to_checkpoint_process_suite():
    folder = Path(__file__).resolve().parents[2] / "experiments" / "r9c-conditional-destination-2026-11-15"
    subprocess.run([sys.executable, "-B", "-m", "unittest", "-v",
                    "test_decision_execution", "test_r9c_conditional_destination"],
                   cwd=folder, check=True, timeout=150)
