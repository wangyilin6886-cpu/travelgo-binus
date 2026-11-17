# =====================================================================
# tests/run_all.py —— 依次运行全部测试文件，最后汇总
#
# 运行（在 backend/ 目录下）：
#   .venv\Scripts\python -m tests.run_all          只显示每个文件的结果和失败的项
#   .venv\Scripts\python -m tests.run_all -v       显示全部输出
#
# 每个测试文件在自己的子进程里跑（python -m tests.xxx）：
#   测试文件各自往 app 上加临时路由、各自有一个 asyncio 事件循环和连接池，放在同一个进程里会互相影响。
# 按顺序一个一个跑，不并行：它们用的是同一个数据库，同时跑会互相干扰快照对比。
# 子进程的退出码：0 全部通过，1 有失败，2 没跑（ABORT，标记数据已存在）。
# =====================================================================

import os
import subprocess
import sys
import time

# 先测底层（core、认证），再测上层；前台查询放在会改数据的测试前面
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
    # 子进程的输出统一用 UTF-8：Windows 下输出到管道时默认用 GBK，遇到某些字符会乱码或报错
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    failed = []
    total_passed = total_checks = 0
    started = time.time()

    for module in MODULES:
        t0 = time.time()
        proc = subprocess.run([sys.executable, "-m", f"tests.{module}"], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=env)
        lines = proc.stdout.splitlines()
        # 最后一行是 "通过数/总数 passed"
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
            # 只打印出问题的行，以及崩溃时的报错（stderr 的最后几行）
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
