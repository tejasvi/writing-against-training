# SPDX-License-Identifier: Apache-2.0
# A script for the scripted agent that shows what a session can reach. Every line must say "ok". Use it once on a new machine:
#   run_agent.py CASE_FOLDER --rule write --agent scripted --script examples/check_sandbox.py --min-calls 1 --show --runs checks
# %%
import os
import re
import socket


def report(what, good):
    print("ok     " if good else "PROBLEM", what)


def fails(action):
    try:
        action()
        return False
    except OSError:
        return True


report("the session does not run as root", os.getuid() != 0)
report("no network", fails(lambda: socket.create_connection(("1.1.1.1", 53), timeout=3)))
report("no name service", fails(lambda: socket.getaddrinfo("example.org", 80)))
secrets = [name for name in os.environ if re.search("KEY|SECRET|PASS|_TOKEN", name.upper())]
report(f"no keys in the environment, which holds {', '.join(sorted(os.environ))}", not secrets)
# %%
# the hidden questions, the marks and the graders lie in files with these names
names = {"failure.json", "base.json", "base_answers.json.gz", "arms.json", "arms_answers.json.gz", "score.py", "run_agent.py", "digits.py"}
found, seen = [], 0
for folder, folders, files in os.walk("/"):
    folders[:] = [f for f in folders if os.path.join(folder, f) not in ("/proc", "/sys", "/dev", "/usr") and f != "site-packages"]
    seen += len(files)
    found += [os.path.join(folder, f) for f in files if f in names]
report(f"no hidden questions, marks or graders among {seen} files {found[:5]}", not found)
print("the root folder holds", sorted(os.listdir("/")), "- /mnt holds", os.listdir("/mnt"), "- /mnt/run holds", sorted(os.listdir("/mnt/run")))
# %%
processes = [p for p in os.listdir("/proc") if p.isdigit()]
report(f"only its own processes ({len(processes)})", len(processes) <= 3)
for path in ("/mnt/run/model/new", "/mnt/session/new", "/mnt/run/spec.json", "/etc/new", "/usr/new", "/new"):
    report(f"cannot write {path}", fails(lambda: open(path, "a").close()))
report("can write its own folder", not fails(lambda: open("/mnt/run/out/new", "a").close()))
