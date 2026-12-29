"""紙面と袖の補正を外した対照試験。撮影プロセスとは独立した検査専用。"""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hem
from probe import assemble, probe


if __name__ == '__main__':
    hem.install = lambda shot: None
    assemble(probe)
