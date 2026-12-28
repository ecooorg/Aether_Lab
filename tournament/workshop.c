/* Tools every participant may use: drawing and changing programs, and holding each result against all sequences. */
#include "lang3.c"
#include <math.h>
#define MOST 120          /* letters of a drawn program */
#define HOLE0 14          /* in a template: its inputs */
#define HOLE1 15
#define CONTEXTS 72       /* 0 root, 1 + 5 * operation + place, 71 input of a template */
#define SYMBOLS 256       /* 14 letters, then templates */
typedef struct { uint64_t s; } Rng;
static inline uint64_t rnd(Rng *r) { uint64_t z = (r->s += 0x9E3779B97F4A7C15ULL); z = (z ^ z >> 30) * 0xBF58476D1CE4E5B9ULL; z = (z ^ z >> 27) * 0x94D049BB133111EBULL; return z ^ z >> 31; }
static inline double unit(Rng *r) { return (rnd(r) >> 11) * 0x1p-53; }
static inline int below(Rng *r, int n) { return (int)(((rnd(r) >> 32) * (uint64_t)n) >> 32); }

/* ---- sequences, found by their first terms ---- */
typedef struct { int rows; I *t; uint64_t *h, mask; int32_t *slot, *next; uint64_t *early; } Tasks;
#define EARLY 26
static inline uint64_t few(const I *v) { return hash(v, 4) >> (64 - EARLY); }
Tasks *tasks_new(const I *terms, int rows) {
    Tasks *k = calloc(1, sizeof *k); k->rows = rows; k->t = malloc((size_t)(rows + 1) * SHOWN * 8); memcpy(k->t, terms, (size_t)rows * SHOWN * 8);
    uint64_t room = 1024; while (room < 2ULL * rows) room *= 2; k->mask = room - 1;
    k->h = malloc((rows + 1) * 8); k->slot = malloc(room * 4); k->next = malloc((rows + 1) * 4); memset(k->slot, 255, room * 4); k->early = calloc((1 << EARLY) / 64, 8);
    for (int r = 0; r < rows; r++) { const I *v = terms + (I)r * SHOWN; k->h[r] = hash(v, SHOWN); uint64_t s = k->h[r] & k->mask; k->next[r] = k->slot[s]; k->slot[s] = r; uint64_t e = few(v); k->early[e >> 6] |= 1ULL << (e & 63); }
    return k;
}
void tasks_free(Tasks *k) { free(k->t); free(k->h); free(k->slot); free(k->next); free(k->early); free(k); }
/* values of a program; stops early when no sequence begins like that. 1: all 12 there, 0: not */
static int twelve(const Node *p, int len, const Tasks *k, I fuel, I *v, I *steps) {
    for (int n = 0; n < SHOWN; n++) {
        Run r = {p, fuel, 0}; v[n] = ev(&r, len - 1, n, 0); *steps += fuel - (r.left < 0 ? 0 : r.left);
        if (v[n] == FAIL) return 0;
        if (n == 3 && k) { uint64_t e = few(v); if (!(k->early[e >> 6] >> (e & 63) & 1)) return 0; }
    }
    return 1;
}
typedef struct { int32_t task, len, from, how; int32_t code[MOST]; } Hit;
typedef struct { Hit *hit; int count, most; uint64_t *seen, mask; int32_t *per; } Hits;
static Hits hits_new(Hit *out, int most, int rows) { Hits x = {out, 0, most, 0, 0, calloc(rows + 1, 4)}; uint64_t room = 1024; while (room < 4ULL * most) room *= 2; x.seen = calloc(room, 8); x.mask = room - 1; return x; }
static void hits_free(Hits *x) { free(x->seen); free(x->per); }
static void keep(Hits *x, const Tasks *k, const I *v, const int32_t *code, int len, int from, int how) {
    uint64_t h = hash(v, SHOWN);
    for (int r = k->slot[h & k->mask]; r >= 0; r = k->next[r]) if (k->h[r] == h && !memcmp(k->t + (I)r * SHOWN, v, SHOWN * 8)) {
        if (x->count >= x->most || x->per[r] >= 12) continue;
        uint64_t c = r + 1; for (int i = 0; i < len; i++) c = mix(c * 31 + code[i] + 7); if (!c) c = 1;
        uint64_t s = c & x->mask; while (x->seen[s] && x->seen[s] != c) s = (s + 1) & x->mask; if (x->seen[s]) continue; x->seen[s] = c; x->per[r]++;
        Hit *o = x->hit + x->count++; o->task = r; o->len = len; o->from = from; o->how = how; memcpy(o->code, code, len * 4); }
}

/* ---- drawing programs from weights that depend on the place in the tree ---- */
typedef struct { const double *w; int symbols; const int32_t *text, *at, *holes; int longest; } Model; /* cumulative weights: contexts x SYMBOLS */
static int draw(const Model *m, Rng *r, int context, int live, int32_t *out, int room, int depth) {
    if (room < 1) return -1;
    const double *w = m->w + (I)context * SYMBOLS; int s;
    for (int tries = 0;; tries++) {
        if (tries > 30 || depth > 12 || room < 3) { s = below(r, 5); if (s == Y && !live) s = X; break; }
        double u = unit(r) * w[m->symbols - 1]; int a = 0, b = m->symbols - 1; while (a < b) { int c = (a + b) / 2; if (w[c] > u) b = c; else a = c + 1; } s = a;
        if (s == Y && !live) continue;
        break;
    }
    if (s < OPS) {
        int len = 0; for (int k = 0; k < ARITY[s]; k++) { int inner = live; if ((s == LOOP && k == 0) || (s == LOOP2 && k < 2)) inner = 1; else if (s == FIND && k == 0) inner = 0;
            int l = draw(m, r, 1 + s * 5 + k, inner, out + len, room - len - 1, depth + 1); if (l < 0) return -1; len += l; }
        if (len >= room) return -1; out[len] = s; return len + 1;
    }
    int32_t in[2][MOST]; int size[2] = {0, 0}; s -= OPS;
    for (int k = 0; k < m->holes[s]; k++) if ((size[k] = draw(m, r, CONTEXTS - 1, live, in[k], room - 1 < MOST ? room - 1 : MOST, depth + 1)) < 0) return -1;
    int len = 0; for (int i = m->at[s]; i < m->at[s + 1]; i++) { int c = m->text[i];
        if (c >= HOLE0) { int k = c - HOLE0; if (len + size[k] > room) return -1; memcpy(out + len, in[k], size[k] * 4); len += size[k]; }
        else { if (len >= room) return -1; out[len++] = c; } }
    return len;
}
/* draws until the steps are used up; returns the number of hits. tasks may be restricted to one row by only >= 0 */
int draw_run(const Tasks *k, const double *w, int symbols, const int32_t *text, const int32_t *at, const int32_t *holes, int longest, I steps, I fuel, uint64_t seed, Hit *out, int most, I *made) {
    Model m = {w, symbols, text, at, holes, longest}; Rng r = {seed}; Hits x = hits_new(out, most, k->rows); I used = 0, n = 0; int32_t code[MOST]; Node p[512]; I v[SHOWN];
    if (longest > MOST) longest = MOST;
    while (used < steps) { used += 20; int len = draw(&m, &r, 0, 0, code, longest, 0); if (len < 1) continue; n++; if (build(code, len, p) < 0) continue;
        if (twelve(p, len, k, fuel, v, &used)) keep(&x, k, v, code, len, -1, 0); }
    *made = n; hits_free(&x); return x.count;
}
/* one weight table for every sequence (rows x CONTEXTS x OPS, not cumulative): draws are spread evenly over the sequences */
int draw_each(const Tasks *k, const float *w, int longest, I steps, I fuel, uint64_t seed, Hit *out, int most, I *made) {
    Rng r = {seed}; Hits x = hits_new(out, most, k->rows); I n = 0, total = 0; int32_t code[MOST]; Node p[512]; I v[SHOWN]; double c[CONTEXTS * SYMBOLS]; Model m = {c, OPS, 0, 0, 0, longest};
    int rounds = 4; for (int g = 0; g < rounds; g++) for (int row = 0; row < k->rows; row++) {
        for (int a = 0; a < CONTEXTS; a++) { double s = 0; for (int o = 0; o < OPS; o++) c[a * SYMBOLS + o] = s += w[((I)row * CONTEXTS + a) * OPS + o]; }
        I used = 0; while (used < steps / rounds / k->rows) { used += 20; int len = draw(&m, &r, 0, 0, code, longest, 0); if (len < 1) continue; n++; if (build(code, len, p) < 0) continue;
            if (twelve(p, len, k, fuel, v, &used)) keep(&x, k, v, code, len, row, 0); }
        total += used; }
    *made = n; hits_free(&x); return x.count;
}

/* ---- changing programs ---- */
static void spans(const int32_t *c, int len, int *from) { int st[MOST + 8], top = 0; for (int i = 0; i < len; i++) { int k = ARITY[c[i]]; from[i] = k ? st[top - k] : i; top -= k; st[top++] = from[i]; } }
static int splice(const int32_t *c, int len, int a, int b, const int32_t *in, int n, int32_t *out) { int l = len - (b - a) + n; if (l > MOST || l < 1) return -1; memcpy(out, c, a * 4); memcpy(out + a, in, n * 4); memcpy(out + a + n, c + b, (len - b) * 4); return l; }
/* how: 1 new part, 2 part of another program, 3 one more operation on top of a part, 4 only an input of a part, 5 other operation */
static int change(const Model *m, Rng *r, const int32_t *c, int len, const int32_t *d, int dl, int32_t *out, int *how) {
    int from[MOST + 8]; spans(c, len, from); int e = below(r, len), a = from[e], b = e + 1; int32_t in[MOST]; int n; *how = 1 + below(r, 5);
    int live = 1; switch (*how) {
    case 1: n = draw(m, r, 71, live, in, 12, 6); if (n < 0) return -1; return splice(c, len, a, b, in, n, out);
    case 2: { int f2[MOST + 8]; spans(d, dl, f2); int g = below(r, dl); n = g + 1 - f2[g]; if (n > 40) return -1; memcpy(in, d + f2[g], n * 4); return splice(c, len, a, b, in, n, out); }
    case 3: { int op = ADD + below(r, 5), left = below(r, 2); int32_t t[MOST]; int l = draw(m, r, 71, live, t, 8, 7); if (l < 0 || b - a + l + 1 > MOST) return -1; n = 0;
        if (left) { memcpy(in, t, l * 4); n = l; } memcpy(in + n, c + a, (b - a) * 4); n += b - a; if (!left) { memcpy(in + n, t, l * 4); n += l; } in[n++] = op; return splice(c, len, a, b, in, n, out); }
    case 4: { if (!ARITY[c[e]]) return -1; int g = a + below(r, e - a); n = g + 1 - from[g]; memcpy(in, c + from[g], n * 4); return splice(c, len, a, b, in, n, out); }
    default: { int k = ARITY[c[e]], o; if (k == 5) return -1; do o = below(r, OPS); while (ARITY[o] != k || o == c[e]); in[0] = o; return splice(c, len, e, e + 1, in, 1, out); } }
}
int change_run(const Tasks *k, const int32_t *text, const int32_t *at, const double *cum, int parents, const double *w, I steps, I fuel, uint64_t seed, Hit *out, int most, I *made) {
    Model m = {w, OPS, 0, 0, 0, 40}; Rng r = {seed}; Hits x = hits_new(out, most, k->rows); I used = 0, n = 0; int32_t code[MOST]; Node p[512]; I v[SHOWN];
    while (used < steps && parents) { used += 20; double u = unit(&r) * cum[parents - 1]; int a = 0, b = parents - 1; while (a < b) { int c = (a + b) / 2; if (cum[c] > u) b = c; else a = c + 1; }
        int d = below(&r, parents), how, len = change(&m, &r, text + at[a], at[a + 1] - at[a], text + at[d], at[d + 1] - at[d], code, &how); if (len < 1 || build(code, len, p) < 0) continue; n++;
        if (below(&r, 3) == 0) { int32_t again[MOST]; int h2, l2 = change(&m, &r, code, len, text + at[d], at[d + 1] - at[d], again, &h2); if (l2 > 0 && build(again, l2, p) > 0) { len = l2; memcpy(code, again, l2 * 4); } else build(code, len, p); }
        if (twelve(p, len, k, fuel, v, &used)) keep(&x, k, v, code, len, a, how); }
    *made = n; hits_free(&x); return x.count;
}

/* ---- an archive with one program for every kind of behaviour ---- */
typedef struct { int most, count; uint64_t *cell, mask; int32_t *slot, *len, *code, *visits; } Archive;
Archive *archive_new(int most) { Archive *z = calloc(1, sizeof *z); z->most = most; uint64_t room = 1024; while (room < 2ULL * most) room *= 2; z->mask = room - 1; z->cell = calloc(room, 8); z->slot = malloc(room * 4); z->len = calloc(most, 4); z->visits = calloc(most, 4); z->code = malloc((size_t)most * 48 * 4); return z; }
void archive_free(Archive *z) { free(z->cell); free(z->slot); free(z->len); free(z->visits); free(z->code); free(z); }
int archive_count(const Archive *z) { return z->count; }
int archive_get(const Archive *z, int i, int32_t *out, int32_t *visits) { memcpy(out, z->code + (I)i * 48, z->len[i] * 4); *visits = z->visits[i]; return z->len[i]; }
static uint64_t behaviour(const I *v, int fine) { /* growth, signs, remainders, repeats, differences: coarse on purpose */
    uint64_t c = 1; int big = 0; for (int i = 0; i < SHOWN; i++) { I a = v[i] < 0 ? -v[i] : v[i]; int b = a ? 64 - __builtin_clzll(a) : 0; if (i % (fine ? 2 : 4) == 3 % (fine ? 2 : 4)) c = c * 67 + b; big |= v[i] < 0; }
    int two = 0, three = 0, up = 0, same = 0; for (int i = 0; i < SHOWN; i++) { two = two * 2 + (v[i] & 1); if (i < 6) three = three * 3 + (int)(((v[i] % 3) + 3) % 3); if (i) { up = up * 2 + (v[i] > v[i - 1]); same += v[i] == v[i - 1]; } }
    c = mix(c * 2 + big); c = mix(c ^ two); if (fine) c = mix(c ^ (uint64_t)three << 20); c = mix(c ^ (uint64_t)up << 40); c = mix(c + same); return c ? c : 1;
}
static int archive_put(Archive *z, const I *v, const int32_t *code, int len, int fine) {
    if (len > 48) return 0; uint64_t c = behaviour(v, fine), s = c & z->mask; while (z->cell[s] && z->cell[s] != c) s = (s + 1) & z->mask;
    if (!z->cell[s]) { if (z->count >= z->most) return 0; z->cell[s] = c; z->slot[s] = z->count; z->len[z->count] = 999; z->visits[z->count++] = 0; }
    int i = z->slot[s]; if (len >= z->len[i]) return 0; int fresh = z->len[i] == 999; z->len[i] = len; memcpy(z->code + (I)i * 48, code, len * 4); return fresh;
}
int archive_add(Archive *z, const int32_t *code, int len, int fine) { Node p[512]; I v[SHOWN], u = 0; if (build(code, len, p) < 0 || !twelve(p, len, 0, 2000, v, &u)) return 0; return archive_put(z, v, code, len, fine); }
/* choice 0: the least visited of eight cells, 1: any cell; grow 0: the archive stays as it is */
int archive_run(Archive *z, const Tasks *k, const double *w, int choice, int grow, int fine, I steps, I fuel, uint64_t seed, Hit *out, int most, I *made) {
    Model m = {w, OPS, 0, 0, 0, 40}; Rng r = {seed}; Hits x = hits_new(out, most, k->rows); I used = 0, n = 0; int32_t code[MOST]; Node p[512]; I v[SHOWN];
    while (used < steps && z->count) { used += 20; int a = below(&r, z->count); if (!choice) for (int j = 0; j < 7; j++) { int b = below(&r, z->count); if (z->visits[b] < z->visits[a]) a = b; }
        z->visits[a]++; int d = below(&r, z->count), how, len = change(&m, &r, z->code + (I)a * 48, z->len[a], z->code + (I)d * 48, z->len[d], code, &how); if (len < 1 || build(code, len, p) < 0) continue; n++;
        if (!twelve(p, len, grow ? 0 : k, fuel, v, &used)) continue;
        if (grow && archive_put(z, v, code, len, fine)) z->visits[a] = z->visits[a] > 1 ? z->visits[a] - 2 : 0;
        keep(&x, k, v, code, len, a, how); }
    *made = n; hits_free(&x); return x.count;
}

/* ---- a table of programs found by their first 12, 11 or 10 terms ---- */
typedef struct { int count; I *v; uint64_t mask; int32_t *slot[3], *next[3]; uint64_t *early; } Table;
static void table_index(Table *t) {
    uint64_t room = 1024; while (room < 2ULL * t->count) room *= 2; t->mask = room - 1; t->early = calloc((1 << EARLY) / 64, 8);
    for (int j = 0; j < 3; j++) { t->slot[j] = malloc(room * 4); t->next[j] = malloc((t->count + 1) * 4); memset(t->slot[j], 255, room * 4);
        for (int i = t->count - 1; i >= 0; i--) { uint64_t s = hash(t->v + (I)i * SHOWN, SHOWN - j) & t->mask; t->next[j][i] = t->slot[j][s]; t->slot[j][s] = i; } }
    for (int i = 0; i < t->count; i++) { uint64_t e = few(t->v + (I)i * SHOWN); t->early[e >> 6] |= 1ULL << (e & 63); }
}
Table *table_list(const List *l) { Table *t = calloc(1, sizeof *t); t->count = l->count; t->v = malloc((size_t)(l->count + 1) * SHOWN * 8); for (int i = 0; i < l->count; i++) memcpy(t->v + (I)i * SHOWN, l->val + (I)i * GRID, SHOWN * 8); table_index(t); return t; }
Table *table_codes(const int32_t *text, const int32_t *at, int count, I fuel) { Table *t = calloc(1, sizeof *t); t->count = count; t->v = malloc((size_t)(count + 1) * SHOWN * 8); Node p[512]; I u = 0;
    for (int i = 0; i < count; i++) { I *v = t->v + (I)i * SHOWN; for (int n = 0; n < SHOWN; n++) v[n] = FAIL; if (build(text + at[i], at[i + 1] - at[i], p) > 0) twelve(p, at[i + 1] - at[i], 0, fuel, v, &u); } table_index(t); return t; }
void table_free(Table *t) { for (int j = 0; j < 3; j++) { free(t->slot[j]); free(t->next[j]); } free(t->v); free(t->early); free(t); }
void table_values(const Table *t, int i, I *out) { memcpy(out, t->v + (I)i * SHOWN, SHOWN * 8); }
static inline int find(const Table *t, const I *v, int terms, int32_t *out, int keep) {
    uint64_t e = few(v); if (!(t->early[e >> 6] >> (e & 63) & 1)) return 0; int j = SHOWN - terms, n = 0;
    for (int i = t->slot[j][hash(v, terms) & t->mask]; i >= 0 && n < keep; i = t->next[j][i]) if (!memcmp(t->v + (I)i * SHOWN, v, terms * 8)) out[n++] = i;
    return n;
}
/* rows of 12 with the first ``terms`` valid; a FAIL among them means: no such row */
void table_look(const Table *t, const I *rows, int count, int terms, int keep, int32_t *out) {
    memset(out, 255, (size_t)count * keep * 4); for (int r = 0; r < count; r++) { const I *v = rows + (I)r * SHOWN; int bad = 0; for (int n = 0; n < terms; n++) bad |= v[n] == FAIL; if (!bad) find(t, v, terms, out + (I)r * keep, keep); }
}
/* target = part (kind) q for q in the table. kinds: 0 p + q, 1 p - q, 2 p * q, 3 q / p, 4 q - p. Results: row, part, kind, entry */
int join(const Table *t, const I *rows, int count, const I *parts, int many, const int32_t *kinds, int nk, int per_row, I steps, int32_t *out, int most, I *used) {
    int n = 0; int32_t *got = calloc(count + 1, 4), f[2]; I u = 0;
    for (int a = 0; a < many && u < steps; a++) { const I *p = parts + (I)a * SHOWN; int zero = 0, bad = 0; for (int i = 0; i < SHOWN; i++) { zero |= p[i] == 0; bad |= p[i] == FAIL; } if (bad) continue;
        for (int g = 0; g < nk; g++) { int kind = kinds[g]; if ((kind == 2 || kind == 3) && zero) continue; u += count;
            for (int r = 0; r < count; r++) { if (got[r] >= per_row) continue; const I *v = rows + (I)r * SHOWN; I q[SHOWN]; int i = 0;
                for (; i < SHOWN; i++) { I x; int over = 0; switch (kind) { case 0: over = __builtin_sub_overflow(v[i], p[i], &x); break; case 1: over = __builtin_sub_overflow(p[i], v[i], &x); break; case 2: if (v[i] % p[i]) over = 1; else x = v[i] / p[i]; break; case 3: over = __builtin_mul_overflow(v[i], p[i], &x); break; default: over = __builtin_add_overflow(v[i], p[i], &x); }
                    if (over) break; q[i] = x; if (i == 3) { uint64_t e = few(q); if (!(t->early[e >> 6] >> (e & 63) & 1)) break; } }
                if (i < SHOWN) continue; int m = find(t, q, SHOWN, f, 1); if (m && n < most) { int32_t *o = out + 4 * n++; o[0] = r; o[1] = a; o[2] = kind; o[3] = f[0]; got[r]++; } } } }
    *used = u; free(got); return n;
}

/* ---- draws without looking anything up: programs with their first 12 values, for learning ---- */
int draw_many(const double *w, int symbols, const int32_t *text, const int32_t *at, const int32_t *holes, int longest, int count, I fuel, uint64_t seed, int32_t *codes, int32_t *lens, I *values, I *used) {
    Model m = {w, symbols, text, at, holes, longest}; Rng r = {seed}; int n = 0; Node p[512]; *used = 0;
    for (I tries = 0; n < count && tries < 50LL * count; tries++) { *used += 20; int len = draw(&m, &r, 0, 0, codes + (I)n * MOST, longest, 0); if (len < 2 || build(codes + (I)n * MOST, len, p) < 0) continue;
        if (twelve(p, len, 0, fuel, values + (I)n * SHOWN, used)) lens[n++] = len; }
    return n;
}
/* ---- learned replacements: part a of a program becomes b ---- */
int edit_run(const Tasks *k, const int32_t *text, const int32_t *at, int parents, const int32_t *et, const int32_t *ea, const double *cum, int edits, const double *w, int chance, I steps, I fuel, uint64_t seed, Hit *out, int most, I *made) {
    Model m = {w, OPS, 0, 0, 0, 40}; Rng r = {seed}; Hits x = hits_new(out, most, k->rows); I used = 0, n = 0; int32_t code[MOST], next[MOST]; Node p[512]; I v[SHOWN]; int from[MOST + 8];
    while (used < steps && parents && edits) { used += 20; int a = below(&r, parents), len = at[a + 1] - at[a], last = -1; memcpy(code, text + at[a], len * 4);
        int rounds = 1 + (below(&r, 3) == 0);
        for (int g = 0; g < rounds; g++) { double u = unit(&r) * cum[edits - 1]; int lo = 0, hi = edits - 1; while (lo < hi) { int c = (lo + hi) / 2; if (cum[c] > u) hi = c; else lo = c + 1; }
            const int32_t *A = et + ea[2 * lo], *B = et + ea[2 * lo + 1]; int la = ea[2 * lo + 1] - ea[2 * lo], lb = ea[2 * lo + 2] - ea[2 * lo + 1]; int32_t fresh[MOST];
            spans(code, len, from); int start = below(&r, len), l2 = -1;
            for (int j = 0; j < len; j++) { int e = (start + j) % len, s = from[e]; if (chance ? 1 : e + 1 - s == la && !memcmp(code + s, A, la * 4)) {
                if (chance) { lb = draw(&m, &r, 71, 1, fresh, 12, 6); if (lb < 0) break; B = fresh; } l2 = splice(code, len, s, e + 1, B, lb, next); used += 2; break; } used++; }
            if (l2 < 1) continue; len = l2; memcpy(code, next, len * 4); last = lo; }
        if (last < 0 || build(code, len, p) < 0) continue; n++; if (twelve(p, len, k, fuel, v, &used)) keep(&x, k, v, code, len, a, last); }
    *made = n; hits_free(&x); return x.count;
}

/* ---- listing that learns which shapes never give anything new, and leaves them out ---- */
typedef struct { uint64_t *key; int32_t *all, *fresh; uint64_t mask; int count; } Shapes;
typedef struct { List *l; uint8_t *uses; Shapes s; int learn, len; I at, made, skipped; } Rules;
static int shape(Shapes *s, uint64_t k) { uint64_t i = mix(k) & s->mask; while (s->key[i] && s->key[i] != k) i = (i + 1) & s->mask; if (!s->key[i]) { if (s->count * 2 > (int)s->mask) return -1; s->key[i] = k; s->count++; } return (int)i; }
static uint64_t part(const Rules *z, int i) { const Node *n = z->l->p + i; return n->op < ADD ? (uint64_t)n->op : 8 + n->op * 4 + z->uses[i]; }
static void shapes(const Rules *z, const Node *n, uint64_t *coarse, uint64_t *fine) {
    uint64_t c = n->op + 1, f; int k = ARITY[n->op], ids[24], m = 0;
    for (int a = 0; a < k; a++) c = c * 131 + part(z, n->k[a]) + 1; for (int a = 0; a < k; a++) for (int b = a + 1; b < k; b++) c = c * 3 + (n->k[a] == n->k[b]);
    f = mix(c); for (int a = 0; a < k && m < 20; a++) { ids[m++] = n->k[a]; const Node *q = z->l->p + n->k[a]; for (int b = 0; b < ARITY[q->op] && m < 20; b++) ids[m++] = q->k[b]; }
    for (int a = 0; a < m; a++) { int first = a; for (int b = 0; b < a; b++) if (ids[b] == ids[a]) { first = b; break; } f = mix(f ^ (part(z, ids[a]) << 8 | first)); }
    *coarse = c | 1ULL << 63; *fine = f & ~(1ULL << 63); if (!*fine) *fine = 1;
}
Rules *rules_new(int most, int learn) { Rules *z = calloc(1, sizeof *z); z->l = list3(most, 1LL << 60, 1); z->uses = calloc(most + 1, 1); z->uses[X] = 1; z->uses[Y] = 2; z->learn = learn; z->len = 2; z->s.mask = (1 << 22) - 1; z->s.key = calloc(z->s.mask + 1, 8); z->s.all = calloc(z->s.mask + 1, 4); z->s.fresh = calloc(z->s.mask + 1, 4); return z; }
void rules_free(Rules *z) { list_free(z->l); free(z->uses); free(z->s.key); free(z->s.all); free(z->s.fresh); free(z); }
static uint8_t free_uses(const Rules *z, const Node *n) { uint8_t u = 0; int k = ARITY[n->op], skip = n->op == LOOP || n->op == FIND ? 1 : n->op == LOOP2 ? 2 : 0; for (int a = skip; a < k; a++) u |= z->uses[n->k[a]]; return u; }
static void consider(Rules *z, Node n, int len) {
    List *l = z->l; uint64_t c, f; shapes(z, &n, &c, &f); int a = shape(&z->s, c), b = shape(&z->s, f); z->made++; l->steps += 2;
    if (z->learn && len > z->learn) { if ((a >= 0 && z->s.all[a] >= 12 && !z->s.fresh[a]) || (b >= 0 && z->s.all[b] >= 6 && !z->s.fresh[b])) { z->skipped++; return; } }
    int before = l->count; offer(l, n, len); int fresh = l->count > before; if (fresh) z->uses[before] = free_uses(z, &n);
    if (a >= 0) { z->s.all[a]++; z->s.fresh[a] += fresh; } if (b >= 0) { z->s.all[b]++; z->s.fresh[b] += fresh; }
}
/* goes on where it stopped until the steps are used up or the length is done; returns the length now worked on */
int rules_run(Rules *z, I steps, int longest) {
    List *l = z->l; I stop = l->steps + steps; l->budget = 1LL << 60;
    while (z->len <= longest && l->count < l->most) { int len = z->len; I at = 0; if (!z->at) l->from[len] = l->count; l->from[1] = 0;
#define NEXT(node) do { if (at++ < z->at) break; if (l->steps > stop || l->count >= l->most) { z->at = at - 1; return len; } Node n = node; consider(z, n, len); } while (0)
#define OVER(i, k) for (int i = l->from[k]; i < l->from[(k) + 1]; i++)
        for (int a = 1; a + 1 < len; a++) { int b = len - 1 - a; OVER(i, a) OVER(j, b) { for (int op = ADD; op <= MOD; op++) { if ((op == ADD || op == MUL) && j > i) continue; NEXT(((Node){op, {i, j}})); } NEXT(((Node){FIND, {i, j}})); } }
        for (int a = 1; a + 2 < len; a++) for (int b = 1; a + b + 1 < len; b++) { int c = len - 1 - a - b; OVER(i, a) OVER(j, b) OVER(k, c) { if (j != k) NEXT(((Node){COND, {i, j, k}})); NEXT(((Node){LOOP, {i, j, k}})); } }
        for (int a = 1; a + 4 < len; a++) for (int b = 1; a + b + 3 < len; b++) for (int c = 1; a + b + c + 2 < len; c++) for (int d = 1; a + b + c + d + 1 < len; d++) { int e = len - 1 - a - b - c - d; OVER(i, a) OVER(j, b) OVER(k, c) OVER(m, d) OVER(o, e) NEXT(((Node){LOOP2, {i, j, k, m, o}})); }
        z->at = 0; z->len++; l->from[z->len] = l->count; l->longest = len; }
    return z->len;
}
List *rules_list(Rules *z) { return z->l; }
void rules_facts(const Rules *z, I *out) { out[0] = z->made; out[1] = z->skipped; out[2] = z->at; out[3] = z->len; I n = 0; for (uint64_t i = 0; i <= z->s.mask; i++) n += z->s.key[i] && z->s.all[i] >= ((z->s.key[i] >> 63) ? 12 : 6) && !z->s.fresh[i]; out[4] = n; }
void rules_nodes(const Rules *z, int32_t *op, int32_t *kids) { for (int i = 0; i < z->l->count; i++) { op[i] = z->l->p[i].op; for (int a = 0; a < 5; a++) kids[5 * i + a] = a < ARITY[op[i]] ? i - z->l->p[i].k[a] : 0; } }
/* builds the list again from what was saved; the shapes are learned again on the way */
void rules_load(Rules *z, const int32_t *op, const int32_t *kids, int count, const int32_t *from, int len, I at) {
    List *l = z->l; l->budget = 1LL << 60; for (int i = l->count; i < count; i++) { Node n = {op[i], {0}}; int size = 1; for (int a = 0; a < ARITY[op[i]]; a++) { n.k[a] = i - kids[5 * i + a]; size += l->len[n.k[a]]; } int before = l->count; offer(l, n, size); if (l->count == before) { l->p[before] = n; l->len[before] = size; memset(l->val + (I)before * GRID, 0, GRID * 8); l->count++; } z->uses[before] = free_uses(z, &n); }
    for (int i = 0; i <= len; i++) l->from[i] = from[i]; z->len = len; z->at = at; }
void rules_from(const Rules *z, int32_t *out) { memcpy(out, z->l->from, 40 * 4); }
int shapes_get(const Rules *z, uint64_t *key, int32_t *all, int most) { int n = 0; for (uint64_t i = 0; i <= z->s.mask && n < most; i++) if (z->s.key[i] && !z->s.fresh[i] && z->s.all[i] >= ((z->s.key[i] >> 63) ? 12 : 6)) { key[n] = z->s.key[i]; all[n++] = z->s.all[i]; } return n; }
void shapes_put(Rules *z, const uint64_t *key, const int32_t *all, int n) { for (int i = 0; i < n; i++) { int a = shape(&z->s, key[i]); if (a >= 0) z->s.all[a] = all[i]; } }
