"""在電腦上重建 1 秒配時決策樹和 3 組 Double DQN 權重。

請先解壓縮整份交接包。建議使用 Python 3.12 和 NumPy 2.3.5。
在 03_Check 內執行 python -B retrain.py --tree-only 可先快速核對樹。
執行 python -B retrain.py 會一併重訓 3 組網路。全程不連板。
每次另建 retrain_ 開頭的資料夾。正式模型與既有結果一律唯讀。
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[1] / "02_Research"
CODE = ROOT / "competition_auto"
FROZEN = CODE / "short_lead_20261213" / "frozen" / "submission_study" / "inputs"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_new(path, text):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tree-only", action="store_true", help="只重建決策樹，略過網路訓練。")
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(CODE))
    paths = [CODE / "timing_sensitivity" / name for name in ("tree_grid.py", "train_grid.py")]
    paths += [CODE / "dqn_lab" / name for name in ("train.py", "paired.py")]
    paths += [ROOT / "project" / "traffic_core.py"]
    paths += [ROOT / "project" / "embedded" / "model" / name
              for name in ("train_model.py", "synthetic_scenarios.py")]
    for path in paths + [FROZEN / "development_lock.json"]:
        if not path.is_file():
            parser.error(f"缺少 {path}。請完整解壓縮並保留原目錄結構。")
    try:
        # 先載入原訓練模組。它會在匯入 NumPy 前設定單執行緒。
        from timing_sensitivity.train_grid import GRIDS, SEEDS, fit, np
        from timing_sensitivity.tree_grid import train_grid
    except ModuleNotFoundError as error:
        if error.name == "numpy":
            parser.error("請先在目前環境執行 python -m pip install numpy==2.3.5")
        raise
    green = GRIDS[1]
    tree_name = "tree_step1.json"
    fingerprints = json.loads((FROZEN / "development_lock.json").read_bytes())["fingerprints"]
    expected = {tree_name: fingerprints["sources"]["timing_sensitivity/results/" + tree_name]}
    seeds = () if args.tree_only else SEEDS
    for seed in seeds:
        name = f"step1_{seed}.npz"
        expected[name] = fingerprints["nets"][name]
    for name, sha in expected.items():
        if not (FROZEN / name).is_file() or digest(FROZEN / name) != sha:
            parser.error(f"正式參考檔 {name} 缺少或內容與鎖檔不符，已停止。")

    out = Path(tempfile.mkdtemp(prefix="retrain_", dir=HERE))
    print(f"本次輸出在 {out}", flush=True)
    write_new(out / "README.md", "# 1 秒配時模型重建結果\n\n"
              "先看 comparison.json。若缺少這份檔案，表示這次流程未完成。\n\n"
              "tree_step1.json 包含 9 個綠燈選項與決策樹。完整模式另有 3 份 .npz 權重。\n\n"
              "values_equal 比對所有節點或每個參數值，bytes_equal 比對整份檔案。"
              "若數值有差異，可查 max_abs_error 與 Python、NumPy 版本。"
              "本資料夾僅供對照，請保留原始正式模型。\n")
    report = {"python": sys.version.split()[0], "numpy": np.__version__,
              "tree_only": args.tree_only, "checks": {}}

    def record(name, equal, **details):
        sha = digest(out / name)
        report["checks"][name] = dict(values_equal=bool(equal), bytes_equal=sha == expected[name],
                                      sha256=sha, reference_sha256=expected[name], **details)
        status = "數值一致" if equal else "數值有差異"
        print(f"{name}  {status}", flush=True)

    tree = dict(greens=green, nodes=train_grid(green))
    write_new(out / tree_name, json.dumps(tree))
    record(tree_name, json.loads((out / tree_name).read_bytes()) ==
           json.loads((FROZEN / tree_name).read_bytes()), nodes=len(tree["nodes"]))
    for seed in seeds:
        print(f"正在重訓 Double DQN，種子 {seed}", flush=True)
        weights, info = fit(seed, green)
        name = f"step1_{seed}.npz"
        with (out / name).open("xb") as stream:
            np.savez(stream, *weights)
        with np.load(out / name, allow_pickle=False) as new, np.load(FROZEN / name, allow_pickle=False) as ref:
            same_shapes = (set(new.files) == set(ref.files) and
                           all(new[key].shape == ref[key].shape for key in ref.files))
            equal = same_shapes and all(np.array_equal(new[key], ref[key]) for key in ref.files)
            err = max(float(np.abs(new[key] - ref[key]).max()) for key in ref.files) if same_shapes else None
        record(name, equal, seed=seed, updates=info["updates"], max_abs_error=err)
    ok = all(row["values_equal"] for row in report["checks"].values())
    report["all_values_equal"] = ok
    write_new(out / "comparison.json", json.dumps(report, indent=2) + "\n")
    print("已完成本次數值比對。詳見 comparison.json。")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
