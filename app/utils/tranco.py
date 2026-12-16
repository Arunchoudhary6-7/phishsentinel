import csv
from pathlib import Path


class TrancoRankLoader:
    """Small local Tranco CSV reader with a constant-time domain lookup."""

    def __init__(self, csv_path=None):
        self._ranks = {}
        if csv_path:
            self.load(csv_path)

    def load(self, csv_path):
        path = Path(csv_path)
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.reader(handle):
                if len(row) < 2:
                    continue
                try:
                    rank = int(row[0].strip())
                except ValueError:
                    continue
                domain = row[1].strip().lower().rstrip(".")
                if domain:
                    self._ranks[domain] = rank
        return self

    def get_rank(self, domain):
        return self._ranks.get(domain.strip().lower().rstrip("."), 0)


def load_tranco(csv_path):
    return TrancoRankLoader(csv_path)