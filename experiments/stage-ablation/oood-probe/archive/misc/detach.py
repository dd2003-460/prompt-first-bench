"""detach: fork+setsid 起 bash 队列（macOS 无 setsid 二进制；先例 launch_d4r2.sh 同款逻辑）
用法: python3 detach.py <log文件> <队列脚本>
父进程打印子进程 PID 后退出；子进程脱离会话/进程组，stdout/stderr 追加进 log。
"""
import os, sys

log_fp, qscript = sys.argv[1], sys.argv[2]
pid = os.fork()
if pid == 0:
    os.setsid()
    fd = os.open(log_fp, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    os.dup2(fd, 1)
    os.dup2(fd, 2)
    devnull = os.open(os.devnull, os.O_RDONLY)
    os.dup2(devnull, 0)
    os.execvp("bash", ["bash", qscript])
else:
    print(pid)
