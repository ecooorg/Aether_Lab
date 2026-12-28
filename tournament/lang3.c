/* Language 3 of the tournament: evaluation with a step limit, and listing of short programs without repeats. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef int64_t I;
enum { ZERO, ONE, TWO, X, Y, ADD, SUB, MUL, DIV, MOD, COND, LOOP, LOOP2, FIND, OPS };
static const int ARITY[OPS] = {0, 0, 0, 0, 0, 2, 2, 2, 2, 2, 3, 3, 5, 2};
#define BIG ((I)1 << 61)
#define FAIL INT64_MIN
typedef struct { int32_t op, k[5]; } Node;
typedef struct { const Node *p; I left; int depth; } Run;

static I ev(Run *r, int at, I x, I y) {
    const Node *n = r->p + at;
    if (--r->left < 0 || r->depth > 200) { r->left = -1; return FAIL; }
    switch (n->op) {
    case ZERO: return 0; case ONE: return 1; case TWO: return 2; case X: return x; case Y: return y;
    default: break;
    }
    I a, b, v; r->depth++;
#define OUT(e) do { I _v = (e); r->depth--; return _v; } while (0)
#define GET(t, i) if ((t = ev(r, n->k[i], x, y)) == FAIL) OUT(FAIL)
    switch (n->op) {
    case COND: GET(a, 0); OUT(ev(r, n->k[a <= 0 ? 1 : 2], x, y));
    case LOOP: { GET(a, 1); GET(b, 2);
        for (I i = 1; i <= a; i++) if ((b = ev(r, n->k[0], b, i)) == FAIL) OUT(FAIL);
        OUT(b); }
    case LOOP2: { I c; GET(a, 2); GET(b, 3); GET(c, 4);
        for (I i = 1; i <= a; i++) {
            I u = ev(r, n->k[0], b, c); if (u == FAIL) OUT(FAIL);
            I w = ev(r, n->k[1], b, c); if (w == FAIL) OUT(FAIL);
            b = u; c = w; }
        OUT(b); }
    case FIND: { GET(a, 1); if (a < 0) OUT(FAIL);
        for (I m = 0;; m++) { if ((v = ev(r, n->k[0], m, 0)) == FAIL) OUT(FAIL);
            if (v <= 0 && a-- == 0) OUT(m); } }
    default: break;
    }
    GET(a, 0); GET(b, 1); int bad = 0; v = 0;
    switch (n->op) {
    case ADD: bad = __builtin_add_overflow(a, b, &v); break;
    case SUB: bad = __builtin_sub_overflow(a, b, &v); break;
    case MUL: bad = __builtin_mul_overflow(a, b, &v); break;
    case DIV: if (!b) OUT(FAIL); v = a / b; if (a % b && ((a < 0) != (b < 0))) v--; break;
    case MOD: if (!b) OUT(FAIL); v = a % b; if (v && ((v < 0) != (b < 0))) v += b; break;
    default: bad = 1;
    }
    OUT(bad || v > BIG || v < -BIG ? FAIL : v);
}

/* postfix code -> nodes; returns the number of nodes, or -1 */
static int build(const int32_t *code, int len, Node *out) {
    int st[512], top = 0;
    if (len > 512) return -1;
    for (int i = 0; i < len; i++) {
        if (code[i] < 0 || code[i] >= OPS) return -1;
        int k = ARITY[code[i]]; if (top < k) return -1;
        out[i].op = code[i]; for (int j = 0; j < k; j++) out[i].k[j] = st[top - k + j];
        top -= k; st[top++] = i;
    }
    return top == 1 ? len : -1;
}
/* values at x = 0..count-1; returns the steps used, or -1 for a bad program. A failure is INT64_MIN. */
I run3(const int32_t *code, int len, int count, I per_term, I *out) {
    Node p[512]; if (build(code, len, p) < 0) return -1;
    I used = 0;
    for (int n = 0; n < count; n++) { Run r = {p, per_term, 0}; out[n] = ev(&r, len - 1, n, 0); used += per_term - (r.left < 0 ? 0 : r.left); }
    return used;
}
/* values at any places (x, y) */
void at3(const int32_t *code, int len, const I *x, const I *y, int count, I fuel, I *out) {
    Node p[512]; int good = build(code, len, p) > 0;
    for (int n = 0; n < count; n++) { Run r = {p, fuel, 0}; out[n] = good ? ev(&r, len - 1, x[n], y[n]) : FAIL; }
}
/* how many first terms agree; stops at the first wrong one */
int prefix3(const int32_t *code, int len, const I *terms, int count, I per_term, I *steps) {
    Node p[512]; if (build(code, len, p) < 0) return -1;
    *steps = 0;
    for (int n = 0; n < count; n++) { Run r = {p, per_term, 0}; I v = ev(&r, len - 1, n, 0); *steps += per_term - (r.left < 0 ? 0 : r.left); if (v != terms[n]) return n; }
    return count;
}

/* ---- listing: all programs by length, one for every behaviour on a grid of points ---- */
#define SHOWN 12
#define GRID 26
typedef struct { Node *p; int32_t *len; I *val; int count, most; uint64_t *key; int32_t *slot; uint64_t mask; I steps, budget; int from[40]; int longest; } List;
static uint64_t mix(uint64_t h) { h ^= h >> 32; h *= 0x9E3779B97F4A7C15ULL; h ^= h >> 29; h *= 0xBF58476D1CE4E5B9ULL; return h ^ h >> 32; }
static uint64_t hash(const I *v, int n) { uint64_t h = 77; for (int i = 0; i < n; i++) h = mix(h ^ (uint64_t)v[i]) + i; return h ? h : 1; }
static void point(int g, I *x, I *y) {
    static const I px[GRID - SHOWN] = {1, 1, 2, 2, 3, 3, 4, 5, 5, 7, 8, 0, 6, 13}, py[GRID - SHOWN] = {1, 2, 1, 3, 2, 5, 4, 1, 3, 2, 5, 3, 7, 4};
    if (g < SHOWN) { *x = g; *y = 0; } else { *x = px[g - SHOWN]; *y = py[g - SHOWN]; }
}
static void offer(List *l, Node n, int len) {
    if (l->count >= l->most || l->steps > l->budget) return;
    I v[GRID]; int fine = 0; l->p[l->count] = n;
    int lazy = n.op >= COND, dead = 0;
    for (int g = 0; g < GRID; g++) {
        if (lazy && n.op != COND) { I x, y; point(g, &x, &y); Run r = {l->p, 600, 0}; v[g] = ev(&r, l->count, x, y); l->steps += 600 - (r.left < 0 ? 0 : r.left); if (r.left < 0 && ++dead > (g < 4 ? 0 : 3)) return; }
        else {
            l->steps++;
            if (n.op == COND) { I c = l->val[(I)n.k[0] * GRID + g]; v[g] = c == FAIL ? FAIL : l->val[(I)n.k[c <= 0 ? 1 : 2] * GRID + g]; }
            else if (n.op < ADD) { I x, y; point(g, &x, &y); v[g] = n.op == X ? x : n.op == Y ? y : n.op; }
            else { I a = l->val[(I)n.k[0] * GRID + g], b = l->val[(I)n.k[1] * GRID + g], r = 0; int bad = a == FAIL || b == FAIL;
                if (!bad) switch (n.op) {
                    case ADD: bad = __builtin_add_overflow(a, b, &r); break; case SUB: bad = __builtin_sub_overflow(a, b, &r); break;
                    case MUL: bad = __builtin_mul_overflow(a, b, &r); break;
                    case DIV: if (!b) bad = 1; else { r = a / b; if (a % b && ((a < 0) != (b < 0))) r--; } break;
                    case MOD: if (!b) bad = 1; else { r = a % b; if (r && ((r < 0) != (b < 0))) r += b; } break; }
                v[g] = bad || r > BIG || r < -BIG ? FAIL : r; }
        }
        fine += v[g] != FAIL;
    }
    if (fine < GRID / 3) return;
    uint64_t h = hash(v, GRID), s = mix(h) & l->mask;
    while (l->key[s]) { if (l->key[s] == h) return; s = (s + 1) & l->mask; }
    l->key[s] = h; l->slot[s] = l->count; memcpy(l->val + (I)l->count * GRID, v, sizeof v); l->len[l->count++] = len;
}
List *list3(int most, I budget, int longest) {
    List *l = calloc(1, sizeof *l); l->most = most; l->budget = budget; l->p = malloc((size_t)(most + 1) * sizeof(Node)); l->len = malloc((size_t)(most + 1) * 4); l->val = malloc((size_t)(most + 1) * GRID * 8);
    uint64_t room = 1024; while (room < 2ULL * most) room *= 2; l->mask = room - 1; l->key = calloc(room, 8); l->slot = malloc(room * 4);
    for (int op = 0; op < ADD; op++) { Node n = {op, {0}}; offer(l, n, 1); }
    l->from[1] = 0; l->from[2] = l->count;
    if (longest > 38) longest = 38;
    for (int len = 2; len <= longest && l->count < most && l->steps <= budget; len++) {
        l->from[len] = l->count;
#define EACH(i, k) for (int i = l->from[k]; i < l->from[(k) + 1] && l->steps <= budget && l->count < most; i++)
        for (int a = 1; a + 1 < len; a++) { int b = len - 1 - a; if (b < 1) continue;
            EACH(i, a) EACH(j, b) for (int op = ADD; op <= MOD; op++) { if ((op == ADD || op == MUL) && j > i) continue; Node n = {op, {i, j}}; offer(l, n, len); }
            EACH(i, a) EACH(j, b) { Node n = {FIND, {i, j}}; offer(l, n, len); } }
        for (int a = 1; a + 2 < len; a++) for (int b = 1; a + b + 1 < len; b++) { int c = len - 1 - a - b; if (c < 1) continue;
            EACH(i, a) EACH(j, b) EACH(k, c) { Node n = {COND, {i, j, k}}; if (j != k) offer(l, n, len); Node m = {LOOP, {i, j, k}}; offer(l, m, len); } }
        for (int a = 1; a + 4 < len; a++) for (int b = 1; a + b + 3 < len; b++) for (int c = 1; a + b + c + 2 < len; c++) for (int d = 1; a + b + c + d + 1 < len; d++) { int e = len - 1 - a - b - c - d; if (e < 1) continue;
            EACH(i, a) EACH(j, b) EACH(k, c) EACH(m, d) EACH(o, e) { Node n = {LOOP2, {i, j, k, m, o}}; offer(l, n, len); } }
        l->from[len + 1] = l->count; l->longest = len;
    }
    return l;
}
int list_count(const List *l) { return l->count; }
I list_steps(const List *l) { return l->steps; }
int list_len(const List *l, int i) { return l->len[i]; }
int list_longest(const List *l) { return l->longest; }
void list_first(const List *l, int i, I *out) { memcpy(out, l->val + (I)i * GRID, SHOWN * 8); }
static int walk(const List *l, int i, int32_t *out, int at, int most) {
    if (at < 0) return -1;
    const Node *n = l->p + i; for (int k = 0; k < ARITY[n->op]; k++) if ((at = walk(l, n->k[k], out, at, most)) < 0) return -1;
    if (at >= most) return -1; out[at] = n->op; return at + 1;
}
int list_code(const List *l, int i, int32_t *out, int most) { return walk(l, i, out, 0, most); }
/* for every sequence the first entries (shortest first) with its 12 shown terms; out: rows * keep entries or -1 */
void list_look(const List *l, const I *terms, int rows, int keep, int32_t *out) {
    uint64_t room = 1024; while (room < 2ULL * rows) room *= 2; int32_t *slot = malloc(room * 4), *next = malloc(rows * 4); uint64_t *h = malloc(rows * 8);
    memset(slot, 255, room * 4); memset(out, 255, (size_t)rows * keep * 4);
    for (int r = rows - 1; r >= 0; r--) { h[r] = hash(terms + (I)r * SHOWN, SHOWN); uint64_t s = h[r] & (room - 1); next[r] = slot[s]; slot[s] = r; }
    for (int i = 0; i < l->count; i++) { uint64_t e = hash(l->val + (I)i * GRID, SHOWN);
        for (int r = slot[e & (room - 1)]; r >= 0; r = next[r]) if (h[r] == e && !memcmp(terms + (I)r * SHOWN, l->val + (I)i * GRID, SHOWN * 8)) for (int k = 0; k < keep; k++) if (out[(I)r * keep + k] < 0) { out[(I)r * keep + k] = i; break; } }
    free(slot); free(next); free(h);
}
void list_free(List *l) { free(l->p); free(l->len); free(l->val); free(l->key); free(l->slot); free(l); }
