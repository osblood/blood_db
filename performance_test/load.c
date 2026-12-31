/* Load on a Unix socket: CONNS connections, each sends the next message when it has the answers to the one before.
 * load SOCKET http PATH BODY CONNS SECONDS      JSON through hero_router; an answer without "result" is wrong
 * load SOCKET resp DB COMMAND CONNS SECONDS [PIPELINE]   the protocol of Redis; an answer that is an error is wrong
 * Each run of @ becomes random digits, also other ones in each command of a pipeline. Prints one line of JSON.
 * cc -O2 -pthread load.c -o load */
#define _GNU_SOURCE
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

static const char *sock; static char *tmpl; static size_t tmpl_len; static int http, pipeline = 1, db; static uint64_t from, until;
#define SLOTS 100000 /* of 1 us; the last one is all above */
typedef struct { uint64_t good, wrong, broken; uint32_t *us; unsigned seed; char sample[200]; char *buf; size_t cap; } Out;

static uint64_t now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000000ull + t.tv_nsec; }
static int dial(void) {
  struct sockaddr_un a = {.sun_family = AF_UNIX}; strncpy(a.sun_path, sock, sizeof a.sun_path - 1);
  struct timeval tv = {20, 0};
  int fd = socket(AF_UNIX, SOCK_STREAM, 0);
  setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
  if (connect(fd, (struct sockaddr *)&a, sizeof a)) { close(fd); return -1; }
  return fd;
}
/* Where the reply at p ends, or 0 when it is not all there. */
static char *skip(char *p, char *end) {
  char *nl = memchr(p, '\n', end - p); if (!nl) return 0;
  long n = atol(p + 1);
  if (*p == '$') return n < 0 ? nl + 1 : nl + 1 + n + 2 <= end ? nl + 1 + n + 2 : 0;
  if (*p == '*' || *p == '%') {
    if (*p == '%') n *= 2;
    for (p = nl + 1; n > 0; n--) if (p >= end || !(p = skip(p, end))) return 0;
    return p;
  }
  return nl + 1;
}
/* Reads the answers to `want` messages: how many are good, or -1. */
static int answers(Out *o, int fd, int want) {
  size_t have = 0, at = 0; int seen = 0, good = 0;
  for (;;) {
    if (have + 1 >= o->cap) o->buf = realloc(o->buf, o->cap *= 2);
    ssize_t n = recv(fd, o->buf + have, o->cap - have - 1, 0);
    if (n <= 0) return -1;
    have += n; o->buf[have] = 0;
    if (http) {
      char *end = strstr(o->buf, "\r\n\r\n"), *cl = end ? strcasestr(o->buf, "content-length:") : 0;
      if (!cl) continue;
      size_t body = end + 4 - o->buf, need = body + strtoul(cl + 15, 0, 10);
      if (have < need) continue;
      good = memmem(o->buf + body, need - body, "\"result\":", 9) != 0;
      if (!good && !*o->sample) snprintf(o->sample, sizeof o->sample, "%s", o->buf + body);
      return good;
    }
    while (at < have) {
      char *e = skip(o->buf + at, o->buf + have); if (!e) break;
      if (o->buf[at] == '-') { if (!*o->sample) snprintf(o->sample, sizeof o->sample, "%s", o->buf + at); } else good++;
      at = e - o->buf; seen++;
    }
    if (seen == want) return good;
  }
}
static int ask(int fd, const char *m, size_t len) {
  for (size_t sent = 0; sent < len;) { ssize_t n = send(fd, m + sent, len - sent, MSG_NOSIGNAL); if (n <= 0) return 0; sent += n; }
  return 1;
}
static void *run(void *p) {
  Out *o = p; o->buf = malloc(o->cap = 65536); int fd = -1; size_t len = tmpl_len * pipeline; char *m = malloc(len);
  while (now() < until) {
    if (fd < 0) {
      if ((fd = dial()) < 0) { o->broken++; usleep(1000); continue; }
      char s[32]; if (!http && (ask(fd, s, sprintf(s, "SELECT %d\r\n", db)), answers(o, fd, 1) != 1)) { o->broken++; close(fd); fd = -1; continue; }
    }
    for (int k = 0; k < pipeline; k++) memcpy(m + k * tmpl_len, tmpl, tmpl_len);
    for (size_t i = 0; i < len; i++) if (m[i] == '@') m[i] = '0' + rand_r(&o->seed) % 10;
    uint64_t t = now();
    int good = ask(fd, m, len) ? answers(o, fd, pipeline) : -1;
    uint64_t d = now() - t;
    if (good < 0) { o->broken++; close(fd); fd = -1; continue; }
    if (t < from) continue; /* warming up */
    o->good += good; o->wrong += pipeline - good;
    uint64_t us = d / 1000; o->us[us < SLOTS ? us : SLOTS - 1]++;
  }
  return 0;
}
int main(int c, char **v) {
  if (c < 7) return fprintf(stderr, "load SOCKET http PATH BODY CONNS SECONDS | load SOCKET resp DB COMMAND CONNS SECONDS [PIPELINE]\n"), 2;
  sock = v[1]; http = !strcmp(v[2], "http"); int conns = atoi(v[5]); double secs = atof(v[6]);
  if (http) tmpl_len = asprintf(&tmpl, "POST %s HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: %zu\r\n\r\n%s", v[3], strlen(v[4]), v[4]);
  else {
    db = atoi(v[3]); if (c > 7) pipeline = atoi(v[7]);
    tmpl = malloc(1 << 16); char *words = strdup(v[4]); int n = 0; char body[1 << 15]; size_t at = 0;
    for (char *w = strtok(words, " "); w; w = strtok(0, " "), n++) at += sprintf(body + at, "$%zu\r\n%s\r\n", strlen(w), w);
    tmpl_len = sprintf(tmpl, "*%d\r\n", n); memcpy(tmpl + tmpl_len, body, at); tmpl_len += at;
  }
  from = now() + 200000000ull; until = from + (uint64_t)(secs * 1e9);
  pthread_t *t = calloc(conns, sizeof *t); Out *o = calloc(conns, sizeof *o), all = {0}; all.us = calloc(SLOTS, 4);
  for (int i = 0; i < conns; i++) { o[i].us = calloc(SLOTS, 4); o[i].seed = 7919 * (i + 1); pthread_create(&t[i], 0, run, &o[i]); }
  const char *sample = "";
  for (int i = 0; i < conns; i++) {
    pthread_join(t[i], 0); all.good += o[i].good; all.wrong += o[i].wrong; all.broken += o[i].broken;
    if (*o[i].sample) sample = o[i].sample;
    for (int k = 0; k < SLOTS; k++) all.us[k] += o[i].us[k];
  }
  uint64_t n = 0, seen = 0; for (int k = 0; k < SLOTS; k++) n += all.us[k];
  double q[2] = {.5, .99}; int at_us[2] = {0};
  for (int j = 0, k = 0; j < 2; j++) { while (k < SLOTS - 1 && seen + all.us[k] < q[j] * n) seen += all.us[k++]; at_us[j] = k; }
  printf("{\"per_second\":%.0f,\"p50_us\":%d,\"p99_us\":%d,\"good\":%lu,\"wrong\":%lu,\"broken\":%lu}\n", all.good / secs, at_us[0], at_us[1], all.good, all.wrong, all.broken);
  if (*sample) fprintf(stderr, "wrong answer: %s\n", sample);
  return 0;
}
