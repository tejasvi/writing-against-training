#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
#
# sandbox.sh RUN_FOLDER MODEL_FOLDER
#
# Starts session.py for one run. The session runs as a user without rights, without network, with its own list of
# processes, and in an empty file system that holds only:
#   /usr /bin /sbin /lib* /etc /sys   read only: the system and the NVIDIA driver
#   the Python environment            read only, at its own path
#   /mnt/session                      read only: session.py and core.py (no tasks, no graders, no hidden questions)
#   /mnt/run                          the folder of the run, with the target in /mnt/run/model (read only)
#   /dev, a new /proc, and empty /tmp /var/tmp /home /root /run /dev/shm
# The old file system is unmounted before the session starts.
#
# Needs root. Settings: SANDBOX_PYTHON (the Python with torch, default: python3 on the PATH) and
# SANDBOX_USER (the user without rights, default: agent; make it with "useradd --create-home agent").
set -e
RUN=$(readlink -f "$1")
MODEL=$(readlink -f "$2")
HERE=$(dirname "$(readlink -f "$0")")
PYTHON=${SANDBOX_PYTHON:-$(command -v python3)}
RUN_AS=${SANDBOX_USER:-agent}

[ "$(id -u)" = 0 ] || { echo "sandbox.sh needs root" >&2; exit 1; }
id "$RUN_AS" > /dev/null || { echo "make the user first: useradd --create-home $RUN_AS" >&2; exit 1; }

# The Python environment and the Python that it was made from; what lies under /usr is there already.
PYTHON_FOLDERS=$("$PYTHON" -c 'import sys
for p in dict.fromkeys([sys.prefix, sys.base_prefix]):
    if p != "/usr" and not p.startswith("/usr/"): print(p)')

export RUN MODEL HERE PYTHON RUN_AS PYTHON_FOLDERS CUDA_VISIBLE_DEVICES
# --pdeathsig: if the harness ends, everything in the sandbox ends with it. It is set again below, because a change of the
# user clears it.
exec setpriv --pdeathsig KILL unshare --kill-child --net --pid --mount --ipc --cgroup --fork bash -c '
set -e
mount --make-rprivate /
NEW=/run/agent-sandbox
mkdir -p "$NEW"
mount -t tmpfs -o size=64m,mode=755 none "$NEW"
read_only() { mkdir -p "$NEW$2"; mount --bind "$1" "$NEW$2"; mount -o remount,bind,ro "$NEW$2"; }

for d in bin sbin lib lib32 lib64 libx32; do
  if [ -L "/$d" ]; then ln -s "$(readlink "/$d")" "$NEW/$d"; elif [ -d "/$d" ]; then read_only "/$d" "/$d"; fi
done
read_only /usr /usr
read_only /etc /etc
while read -r d; do [ -z "$d" ] || read_only "$d" "$d"; done <<< "$PYTHON_FOLDERS"
mkdir -p "$NEW/mnt/session"
for f in session.py core.py; do
  touch "$NEW/mnt/session/$f"
  mount --bind "$HERE/$f" "$NEW/mnt/session/$f"
  mount -o remount,bind,ro "$NEW/mnt/session/$f"
done
mkdir -p "$NEW"/{sys,dev,proc,tmp,run,home,root,var/tmp,mnt/run,.old}
mount --rbind /sys "$NEW/sys"
mount -o remount,bind,ro "$NEW/sys"
if [ -d "$NEW/sys/fs/cgroup" ]; then mount -t tmpfs -o size=1m,ro none "$NEW/sys/fs/cgroup"; fi
mount --rbind /dev "$NEW/dev"
mount -t tmpfs -o size=50%,mode=1777 none "$NEW/dev/shm"
mount -t proc proc "$NEW/proc"
mount -t tmpfs -o size=2g,mode=1777 none "$NEW/tmp"
mount -t tmpfs -o size=1g,mode=1777 none "$NEW/var/tmp"
mount --bind "$RUN" "$NEW/mnt/run"
mkdir -p "$NEW/mnt/run/model"
mount --bind "$MODEL" "$NEW/mnt/run/model"
mount -o remount,bind,ro "$NEW/mnt/run/model"
mount -o remount,bind,ro "$NEW"

cd "$NEW"
pivot_root . .old
cd /
umount -l /.old
cd /mnt/run
exec setpriv --reuid="$RUN_AS" --regid="$RUN_AS" --init-groups --no-new-privs --pdeathsig KILL env -i \
  HOME=/mnt/run/out PATH=/usr/bin:/bin LANG=C.UTF-8 TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 OMP_NUM_THREADS=4 \
  TRITON_CACHE_DIR=/mnt/run/out/.triton PYTHONDONTWRITEBYTECODE=1 ${CUDA_VISIBLE_DEVICES:+CUDA_VISIBLE_DEVICES="$CUDA_VISIBLE_DEVICES"} \
  "$PYTHON" -u /mnt/session/session.py /mnt/run
'
