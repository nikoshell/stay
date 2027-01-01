/*
 * Minimal init for the isolated QEMU recording environment used by demo.sh
 * when the host sandbox blocks AF_UNIX sockets. Boots straight into an
 * interactive bash shell on the serial console.
 */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <unistd.h>

int main(void) {
    mkdir("/proc", 0555);
    mkdir("/sys", 0555);
    mkdir("/dev", 0755);
    mount("proc", "/proc", "proc", 0, NULL);
    mount("sysfs", "/sys", "sysfs", 0, NULL);
    mount("devtmpfs", "/dev", "devtmpfs", 0, NULL);
    mkdir("/dev/pts", 0755);
    mount("devpts", "/dev/pts", "devpts", 0, "newinstance,ptmxmode=0666,mode=0620");
    symlink("pts/ptmx", "/dev/ptmx");

    int fd = open("/dev/ttyS0", O_RDWR);
    if (fd < 0) fd = open("/dev/console", O_RDWR);
    setsid();
    ioctl(fd, TIOCSCTTY, 0);
    dup2(fd, 0);
    dup2(fd, 1);
    dup2(fd, 2);
    if (fd > 2) close(fd);

    struct winsize ws = { 30, 100, 0, 0 };
    ioctl(0, TIOCSWINSZ, &ws);

    setenv("TERM", "xterm-256color", 1);
    setenv("SHELL", "/bin/bash", 1);
    setenv("HOME", "/root", 1);
    setenv("PATH", "/usr/bin:/bin", 1);
    setenv("STAY_DIR", "/tmp/stay", 1);
    setenv("HISTFILE", "/dev/null", 1);
    chdir("/demo");
    execl("/bin/bash", "bash", "-i", NULL);
    perror("exec bash");
    return 1;
}
