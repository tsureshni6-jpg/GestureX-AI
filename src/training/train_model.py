import csv, json
from pathlib import Path
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, classification_report

def train_model(csv_path, model_path):
    X, y = [], []
    with Path(csv_path).open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("label"):
                X.append([float(row[f"f{i}"]) for i in range(63)])
                y.append(row["label"])
    if len(X) < 30 or len(set(y)) < 2:
        raise ValueError("Collect at least 30 samples across at least 2 different gesture labels before training.")
    X, y = np.asarray(X), np.asarray(y)
    # Stratify only when every class has enough examples.
    counts = {label: int((y == label).sum()) for label in set(y)}
    stratify = y if min(counts.values()) >= 2 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=stratify
    )
    clf = RandomForestClassifier(n_estimators=200, max_depth=18, class_weight="balanced",
                                 random_state=42, n_jobs=-1)
    clf.fit(X_train, y_train)
    pred = clf.predict(X_test)
    labels = sorted(set(y))
    metrics = {
        "accuracy": round(float(accuracy_score(y_test, pred)) * 100, 2),
        "precision": round(float(precision_score(y_test, pred, average="weighted", zero_division=0)) * 100, 2),
        "recall": round(float(recall_score(y_test, pred, average="weighted", zero_division=0)) * 100, 2),
        "f1_score": round(float(f1_score(y_test, pred, average="weighted", zero_division=0)) * 100, 2),
        "samples": int(len(y)), "classes": labels,
        "confusion_matrix": confusion_matrix(y_test, pred, labels=labels).tolist(),
        "class_labels": labels
    }
    model_path = Path(model_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(clf, model_path)
    metrics_path = model_path.parent / "metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return {"trained": True, **metrics}

def read_metrics(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
