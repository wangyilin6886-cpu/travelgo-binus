
import os
import subprocess
import sys
import time

MODULES = [
    "test_core",
    "test_auth",
    "test_catalog",
    "test_bookings",
    "test_admin_destinations_airlines",
    "test_admin_flights",
    "test_admin_products_orders",
    "test_admin_reports",
    "test_admin_users_reviews",
]


def main() -> int:
    verbose = "-v" in sys.argv
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    failed = []
    total_passed = total_checks = 0
    started = time.time()

    for module in MODULES:
        t0 = time.time()
        proc = subprocess.run([sys.executable, "-m", f"tests.{module}"], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=env)
        lines = proc.stdout.splitlines()
        summary = next((line for line in reversed(lines) if line.endswith(" passed")), "")
        if summary:
            passed, count = (int(n) for n in summary.split()[0].split("/"))
            total_passed += passed
            total_checks += count
        status = {0: "OK", 1: "FAILED", 2: "ABORTED"}.get(proc.returncode, f"ERROR (exit {proc.returncode})")
        print(f"{status:8} {module:36} {summary or '-':16} {time.time() - t0:5.1f}s")

        if verbose:
            print(proc.stdout)
        elif proc.returncode != 0:
            for line in lines:
                if line.startswith(("FAIL", "ABORT")):
                    print("         " + line)
            if proc.stderr.strip():
                print("         " + "\n         ".join(proc.stderr.strip().splitlines()[-8:]))
        if proc.returncode != 0:
            failed.append(module)

    print(f"\n{total_passed}/{total_checks} checks passed in {len(MODULES)} files, {time.time() - started:.0f}s")
    if failed:
        print("Not OK:", ", ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
