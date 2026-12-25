#!/usr/bin/env python3
import importlib.util, pathlib, sys, traceback
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
passed = failed = 0
for f in sorted((ROOT / "tests").glob("test_*.py")):
    spec = importlib.util.spec_from_file_location(f.stem, f)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    for name in sorted(dir(mod)):
        if name.startswith("test_"):
            try:
                getattr(mod, name)(); passed += 1; print(f"PASS {f.name}::{name}")
            except Exception:
                failed += 1; print(f"FAIL {f.name}::{name}"); traceback.print_exc()
print(f"{passed} passed, {failed} failed")
raise SystemExit(1 if failed else 0)
