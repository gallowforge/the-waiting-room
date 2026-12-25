"""The commands of the paper kit, with the paper's own figure added:  build.py all|check|build|links FOLDER [--strict]"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / "paper-kit"
sys.path[:0] = [str(KIT), str(HERE)]
import waiting  # noqa: E402

waiting.register()
from kit.cli import main  # noqa: E402

main()
