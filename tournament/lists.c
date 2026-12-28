/* Language 3 with lists: every value is a list whose head is the number. Two operations more: O puts a head in front of a
   list, P takes the head off (what is left of a list of one is 0). Arithmetic works on heads and keeps the tail of the
   first input; a condition, a count and a k-th number read heads; the running number of a loop is a list of one. */
#include "workshop.c"
enum { PUSH = OPS, POP, OPS4 };
#define PLACES (OPS4 * 5 + 2)
#define ROOM 60000
static const int ARITY4[OPS4] = {0, 0, 0, 0, 0, 2, 2, 2, 2, 2, 3, 3, 5, 2, 2, 1};
typedef struct { I v; int32_t next; } Cell;
typedef struct { const Node *p; I left; int depth, used; Cell *c; } Run4;
static int cell(Run4 *r, I v, int next) { if (r->used >= ROOM) { r->left = -1; return -1; } r->c[r->used].v = v; r->c[r->used].next = next; return r->used++; }
static int ev4(Run4 *r, int at, int x, int y) { /* a list as the place of its head; -1: failed */
    const Node *n = r->p + at; if (--r->left < 0 || r->depth > 200) { r->left = -1; return -1; }
    switch (n->op) { case ZERO: case ONE: case TWO: return cell(r, n->op, -1); case X: return x; case Y: return y; default: break; }
    int a, b, d; r->depth++;
#define BACK(e) do { int _v = (e); r->depth--; return _v; } while (0)
#define TAKE(t, i) if ((t = ev4(r, n->k[i], x, y)) < 0) BACK(-1)
#define HEAD(i) (r->c[i].v)
    switch (n->op) {
    case COND: TAKE(a, 0); BACK(ev4(r, n->k[HEAD(a) <= 0 ? 1 : 2], x, y));
    case LOOP: { TAKE(a, 1); TAKE(b, 2); I times = HEAD(a); for (I i = 1; i <= times; i++) { int k = cell(r, i, -1); if (k < 0 || (b = ev4(r, n->k[0], b, k)) < 0) BACK(-1); } BACK(b); }
    case LOOP2: { TAKE(a, 2); TAKE(b, 3); TAKE(d, 4); I times = HEAD(a); for (I i = 1; i <= times; i++) { int u = ev4(r, n->k[0], b, d); if (u < 0) BACK(-1); int w = ev4(r, n->k[1], b, d); if (w < 0) BACK(-1); b = u; d = w; } BACK(b); }
    case FIND: { TAKE(a, 1); I left = HEAD(a); if (left < 0) BACK(-1); int zero = cell(r, 0, -1); if (zero < 0) BACK(-1);
        for (I m = 0;; m++) { int k = cell(r, m, -1); if (k < 0) BACK(-1); int v = ev4(r, n->k[0], k, zero); if (v < 0) BACK(-1); if (HEAD(v) <= 0 && left-- == 0) BACK(k); } }
    case PUSH: TAKE(a, 0); TAKE(b, 1); BACK(cell(r, HEAD(a), b));
    case POP: TAKE(a, 0); BACK(r->c[a].next >= 0 ? r->c[a].next : cell(r, 0, -1));
    default: break; }
    TAKE(a, 0); TAKE(b, 1); I p = HEAD(a), q = HEAD(b), v = 0; int bad = 0;
    switch (n->op) {
    case ADD: bad = __builtin_add_overflow(p, q, &v); break; case SUB: bad = __builtin_sub_overflow(p, q, &v); break; case MUL: bad = __builtin_mul_overflow(p, q, &v); break;
    case DIV: if (!q) BACK(-1); v = p / q; if (p % q && ((p < 0) != (q < 0))) v--; break;
    default: if (!q) BACK(-1); v = p % q; if (v && ((v < 0) != (q < 0))) v += q; }
    if (bad || v > BIG || v < -BIG) BACK(-1); BACK(cell(r, v, r->c[a].next));
}
static int build4(const int32_t *code, int len, Node *out) { int st[512], top = 0; if (len > 500) return -1;
    for (int i = 0; i < len; i++) { if (code[i] < 0 || code[i] >= OPS4) return -1; int k = ARITY4[code[i]]; if (top < k) return -1; out[i].op = code[i]; for (int j = 0; j < k; j++) out[i].k[j] = st[top - k + j]; top -= k; st[top++] = i; }
    return top == 1 ? len : -1; }
static I one(const Node *p, int len, I n, I fuel, Cell *c, I *steps) { Run4 r = {p, fuel, 0, 0, c}; int x = cell(&r, n, -1), y = cell(&r, 0, -1), v = ev4(&r, len - 1, x, y); *steps += fuel - (r.left < 0 ? 0 : r.left); return v < 0 ? FAIL : c[v].v; }
I run4(const int32_t *code, int len, int count, I per_term, I *out) { Node p[512]; if (build4(code, len, p) < 0) return -1; Cell *c = malloc(ROOM * sizeof *c); I used = 0; for (int n = 0; n < count; n++) out[n] = one(p, len, n, per_term, c, &used); free(c); return used; }
static int twelve4(const Node *p, int len, const Tasks *k, I fuel, I *v, Cell *c, I *steps) { for (int n = 0; n < SHOWN; n++) { v[n] = one(p, len, n, fuel, c, steps); if (v[n] == FAIL) return 0; if (n == 3) { uint64_t e = few(v); if (!(k->early[e >> 6] >> (e & 63) & 1)) return 0; } } return 1; }
/* weights: PLACES x OPS4, cumulative; ops: OPS or OPS4, so that the same search runs with and without lists */
static int draw4(const double *w, int ops, Rng *r, int place, int live, int32_t *out, int room, int depth) {
    if (room < 1) return -1; const double *c = w + place * OPS4; int s;
    for (int tries = 0;; tries++) { if (tries > 30 || depth > 12 || room < 3) { s = below(r, 5); if (s == Y && !live) s = X; break; } double u = unit(r) * c[ops - 1]; s = 0; while (s < ops - 1 && c[s] <= u) s++; if (s == Y && !live) continue; break; }
    int len = 0; for (int k = 0; k < ARITY4[s]; k++) { int inner = (s == LOOP && k == 0) || (s == LOOP2 && k < 2) ? 1 : s == FIND && k == 0 ? 0 : live; int l = draw4(w, ops, r, 1 + s * 5 + k, inner, out + len, room - len - 1, depth + 1); if (l < 0) return -1; len += l; }
    if (len >= room) return -1; out[len] = s; return len + 1; }
static void spans4(const int32_t *c, int len, int *from) { int st[MOST + 8], top = 0; for (int i = 0; i < len; i++) { int k = ARITY4[c[i]]; from[i] = k ? st[top - k] : i; top -= k; st[top++] = from[i]; } }
/* half new programs, half right ones with one part new or taken from another right one */
int lists_run(const Tasks *k, const int32_t *text, const int32_t *at, int parents, const double *w, int ops, I steps, I fuel, uint64_t seed, Hit *out, int most, I *made) {
    Rng r = {seed}; Hits x = hits_new(out, most, k->rows); I used = 0, n = 0, v[SHOWN]; int32_t code[MOST], in[MOST], next[MOST]; Node p[512]; int from[MOST + 8]; Cell *c = malloc(ROOM * sizeof *c);
    while (used < steps) { used += 20; int len, a = -1;
        if (!parents || below(&r, 2)) len = draw4(w, ops, &r, 0, 0, code, 32, 0);
        else { a = below(&r, parents); len = at[a + 1] - at[a]; memcpy(code, text + at[a], len * 4); spans4(code, len, from); int e = below(&r, len), l;
            if (below(&r, 2)) l = draw4(w, ops, &r, PLACES - 1, 1, in, 12, 6);
            else { int d = below(&r, parents), dl = at[d + 1] - at[d], f2[MOST + 8]; spans4(text + at[d], dl, f2); int g = below(&r, dl); l = g + 1 - f2[g]; memcpy(in, text + at[d] + f2[g], l * 4); }
            if (l < 0) continue; len = splice(code, len, from[e], e + 1, in, l, next); if (len > 0) memcpy(code, next, len * 4); }
        if (len < 2 || build4(code, len, p) < 0) continue; n++; if (twelve4(p, len, k, fuel, v, c, &used)) keep(&x, k, v, code, len, a, 0); }
    free(c); *made = n; hits_free(&x); return x.count; }
