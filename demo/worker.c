/*
 * Long-running demo worker for STAY.
 *
 * It opts in to ptrace adoption with prctl(PR_SET_PTRACER, PR_SET_PTRACER_ANY),
 * so `stay adopt <pid>` works on default Yama ptrace_scope=1 without changing
 * any kernel setting. It reads commands from stdin after adoption and replies
 * on stdout so the demo can prove the adopted process is alive and interactive.
 */
#define _GNU_SOURCE
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <time.h>
#include <unistd.h>

static long long now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (long long)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}

int main(void) {
    if (prctl(PR_SET_PTRACER, PR_SET_PTRACER_ANY, 0, 0, 0) != 0)
        perror("prctl");
    setvbuf(stdout, NULL, _IOLBF, 0);
    int pid = (int)getpid();
    long long start = now_ms();
    int handled = 0;
    char buf[4096];
    size_t used = 0;
    printf("[worker:%d] started (pid %d)\n", pid, pid);
    printf("[worker] adoption enabled: prctl(PR_SET_PTRACER, PR_SET_PTRACER_ANY)\n");
    fflush(stdout);
    for (;;) {
        struct pollfd pfd = { .fd = 0, .events = POLLIN };
        int r = poll(&pfd, 1, 200);
        if (r <= 0) continue;
        if (!(pfd.revents & POLLIN)) { usleep(200000); continue; }
        ssize_t n = read(0, buf + used, sizeof(buf) - used - 1);
        if (n <= 0) { usleep(200000); continue; }
        used += (size_t)n;
        buf[used] = 0;
        char *nl;
        while ((nl = memchr(buf, '\n', used)) != NULL) {
            *nl = 0;
            char *line = buf;
            while (*line == '\r' || *line == 0x1c) line++;
            char *end = line + strlen(line);
            while (end > line && (end[-1] == '\r' || end[-1] == ' ')) *--end = 0;
            if (*line) {
                handled++;
                long long up = (now_ms() - start) / 1000;
                if (strcmp(line, "ping") == 0)
                    printf("pong from pid %d (uptime %llds)\n", pid, up);
                else if (strcmp(line, "status") == 0)
                    printf("[worker:%d] running; uptime %llds; commands %d\n", pid, up, handled);
                else if (strcmp(line, "quit") == 0 || strcmp(line, "exit") == 0) {
                    printf("[worker] exiting\n");
                    fflush(stdout);
                    return 0;
                } else
                    printf("[worker:%d] echo: %s\n", pid, line);
                fflush(stdout);
            }
            size_t remain = used - (size_t)(nl - buf) - 1;
            memmove(buf, nl + 1, remain);
            used = remain;
            buf[used] = 0;
        }
        if (used >= sizeof(buf) - 1) used = 0;
    }
}
