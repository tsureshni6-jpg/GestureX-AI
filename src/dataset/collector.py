import csv
from pathlib import Path
from collections import Counter

class DatasetCollector:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.columns = ["label"] + [f"f{i}" for i in range(63)]
        if not self.path.exists():
            with self.path.open("w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(self.columns)

    def add(self, label, features):
        if len(features) != 63:
            raise ValueError("Expected 63 landmark features.")
        with self.path.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([label] + [round(float(x), 7) for x in features])
        return self.summary()["labels"].get(label, 0)

    def summary(self):
        counts = Counter()
        if self.path.exists():
            with self.path.open(newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    counts[row["label"]] += 1
        return {"total_samples": sum(counts.values()), "labels": dict(counts)}
