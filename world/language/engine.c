/* Fast interpreter and shared table for the language of programs.
 *
 * Written separately from reference.py; both must give equal values, reasons and step counts.
 * A program arrives as numbers in postfix order (see engine.py). No text is read here.
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#define LARGEST 1000000000000LL
#define MOST_LOOP_STEPS 10000
#define TOO_BIG (INT64_MIN + 1)
#define TOO_LONG (INT64_MIN + 2)
#define NO_TERM (INT64_MIN + 3)
#define ZERO_DIVISION (INT64_MIN + 4)
#define BAD(x) ((x) < -LARGEST)

enum { CONST, POS, STATE, ROUND, TERM, FIRST, ADD, SUB, MUL, DIV, MOD, IF, SUM, PROD, LOOP, PIECE, OPS };
enum { STACK = 256, WIDTH = 64, OFFSETS = 3, INDEXES = 5 };

static inline int64_t limited(__int128 x) { return x > LARGEST || x < -LARGEST ? TOO_BIG : (int64_t)x; }

static inline int64_t two(int op, int64_t x, int64_t y) {
    if (BAD(x)) return x;
    if (BAD(y)) return y;
    switch (op) {
    case ADD: return limited((__int128)x + y);
    case SUB: return limited((__int128)x - y);
    case MUL: return limited((__int128)x * y);
    default: break;
    }
    if (y == 0) return ZERO_DIVISION;
    int64_t q = x / y, r = x % y;
    if (r != 0 && ((r < 0) != (y < 0))) { q -= 1; r += y; }
    return op == DIV ? q : r;
}

static inline int64_t choose(int64_t x, int64_t y, int64_t z) { return BAD(x) ? x : x > 0 ? y : z; }

/* One round of a loop body. Every operation counts as a step. */
static int64_t body(const int32_t *code, int length, int64_t n, int64_t s, int64_t i, int64_t *steps) {
    int64_t stack[STACK];
    int top = 0;
    for (int k = 0; k < length; k += 2) {
        int op = code[k];
        switch (op) {
        case CONST: stack[top++] = code[k + 1]; break;
        case POS: stack[top++] = n; break;
        case STATE: stack[top++] = s; break;
        case ROUND: stack[top++] = i; break;
        case IF:
            top -= 2;
            stack[top - 1] = choose(stack[top - 1], stack[top], stack[top + 1]);
            *steps += 1;
            break;
        default:
            top -= 1;
            stack[top - 1] = two(op, stack[top - 1], stack[top]);
            *steps += 1;
        }
    }
    return stack[0];
}

static int64_t run_loop(const int32_t *code, int length, int operations, int64_t n, int64_t rounds, int64_t start,
                        int64_t *steps) {
    if (BAD(rounds)) return rounds;
    if (BAD(start)) return start;
    if (rounds > 0 && (__int128)rounds * (operations + 1) > MOST_LOOP_STEPS) return TOO_LONG;
    int64_t s = start;
    for (int64_t i = 1; i <= rounds && !BAD(s); i++) s = body(code, length, n, s, i, steps);
    return s;
}

/* Values at positions 0..count-1. LOOP is followed by the length and the operations of its body, then the body.
 * Returns the number of steps, or -1 when the stack would overflow. */
int64_t evaluate(const int32_t *code, int length, int count, const int64_t *terms, int known, int64_t *out) {
    int64_t stack[STACK], steps = 0;
    int64_t *total = malloc(sizeof(int64_t) * (size_t)(length + 1));
    for (int k = 0; k < length; k++) total[k] = code[k] == PROD ? 1 : 0;
    for (int n = 0; n < count; n++) {
        int top = 0;
        for (int k = 0; k < length;) {
            int op = code[k], arg = code[k + 1];
            if (top >= STACK - 2) { free(total); return -1; }
            switch (op) {
            case CONST: stack[top++] = arg; break;
            case POS: stack[top++] = n; break;
            case TERM: {
                int place = n - arg;
                stack[top++] = place < 0 ? NO_TERM : place < known ? terms[place] : out[place];
                steps++;
                break;
            }
            case FIRST: stack[top++] = arg < known ? terms[arg] : NO_TERM; steps++; break;
            case IF:
                top -= 2;
                stack[top - 1] = choose(stack[top - 1], stack[top], stack[top + 1]);
                steps++;
                break;
            case SUM:
            case PROD:
                total[k] = two(op == SUM ? ADD : MUL, total[k], stack[top - 1]);
                stack[top - 1] = total[k];
                steps++;
                break;
            case LOOP: {
                int inside = arg, operations = code[k + 2];
                top -= 1; /* rounds below, start on top */
                steps++;
                stack[top - 1] = run_loop(code + k + 4, inside, operations, n, stack[top - 1], stack[top], &steps);
                k += 2 + inside;
                break;
            }
            default: top -= 1; stack[top - 1] = two(op, stack[top - 1], stack[top]); steps++;
            }
            k += 2;
        }
        out[n] = stack[0];
    }
    free(total);
    return steps;
}

/* ---------------------------------------------------------------- shared table
 *
 * Every program without earlier terms, cheapest first; programs with equal results are kept once.
 * Cost of a program: price of its operation, its parts, and for each part a price for this part in this place.
 * With all prices 1 and 0 the cost is the size.
 */
typedef struct {
    int32_t part[3];
    int16_t op, cost;
} Entry;

typedef struct {
    int32_t part[3];
    int16_t op, cost;
    int16_t operations, has_state;
} Body;

typedef struct {
    int32_t *slots, *next;     /* first row with these values, and the next equal one */
    int64_t mask;
    int from, length, rows;
} Index;

typedef struct {
    int positions, most, count;
    int64_t *values;
    Entry *entries;
    int32_t *slots;
    int64_t slot_mask;
    int32_t *bucket[OPS];      /* entries by top operation, in order of cost */
    int bucket_size[OPS], bucket_room[OPS];
    int *start[OPS];           /* start[op][cost] .. start[op][cost + 1] */
    Body *bodies;
    int body_count;
    int32_t *hits;             /* pairs: sequence, entry */
    int hit_count, hit_room;
    int64_t steps, budget;
    int shown, sequences;
    const int64_t *terms;
    Index index[INDEXES];      /* wanted values by their first position, then two shorter starts for closeness */
    int32_t *reach;            /* longest start met by any program, for wanted values from position 0 */
    int32_t *kept;
    const int32_t *room;       /* how many hits are kept for each wanted row */
    int done_cost;
} Table;

static uint64_t mix(const int64_t *v, int count) {
    uint64_t h = 0x9E3779B97F4A7C15ULL;
    for (int k = 0; k < count; k++) {
        h ^= (uint64_t)v[k];
        h *= 0xFF51AFD7ED558CCDULL;
        h ^= h >> 32;
    }
    return h;
}

static void add_hit(Table *t, int sequence, int entry) {
    if (t->hit_count == t->hit_room) {
        t->hit_room = t->hit_room ? 2 * t->hit_room : 1024;
        t->hits = realloc(t->hits, sizeof(int32_t) * 2 * (size_t)t->hit_room);
    }
    t->hits[2 * t->hit_count] = sequence;
    t->hits[2 * t->hit_count + 1] = entry;
    t->hit_count++;
}

/* Keeps a program unless its results are known, fail too late, or the table is full. 0 means stop. */
static int offer(Table *t, const int64_t *v, int op, int a, int b, int c, int cost) {
    int n = t->positions;
    t->steps += n;
    if (t->steps > t->budget) return 0;
    for (int k = 2; k < n; k++)
        if (BAD(v[k])) return 1;
    int64_t place = (int64_t)(mix(v, n) & (uint64_t)t->slot_mask);
    while (t->slots[place] >= 0) {
        if (!memcmp(t->values + (int64_t)t->slots[place] * n, v, sizeof(int64_t) * (size_t)n)) return 1;
        place = (place + 1) & t->slot_mask;
    }
    if (t->count == t->most) return 0;
    int id = t->count++;
    t->slots[place] = id;
    memcpy(t->values + (int64_t)id * n, v, sizeof(int64_t) * (size_t)n);
    t->entries[id] = (Entry){{a, b, c}, (int16_t)op, (int16_t)cost};
    if (t->bucket_size[op] == t->bucket_room[op]) {
        t->bucket_room[op] = t->bucket_room[op] ? 2 * t->bucket_room[op] : 256;
        t->bucket[op] = realloc(t->bucket[op], sizeof(int32_t) * (size_t)t->bucket_room[op]);
    }
    t->bucket[op][t->bucket_size[op]++] = id;
    for (int j = 0; j < INDEXES; j++) {
        const Index *x = t->index + j;
        if (!x->rows) continue;
        int64_t at = (int64_t)(mix(v + x->from, x->length) & (uint64_t)x->mask);
        while (x->slots[at] >= 0) {
            int s = x->slots[at];
            if (!memcmp(t->terms + (int64_t)s * t->shown + x->from, v + x->from, sizeof(int64_t) * (size_t)x->length)) {
                for (; s >= 0; s = x->next[s]) {
                    if (x->from == 0 && t->reach[s] < x->length) t->reach[s] = x->length;
                    if (j < OFFSETS && t->kept[s] < t->room[s]) { t->kept[s]++; add_hit(t, s, id); }
                }
                break;
            }
            at = (at + 1) & x->mask;
        }
    }
    return 1;
}

static int64_t body_value(const Body *all, int id, int64_t n, int64_t s, int64_t i, int64_t *steps) {
    const Body *b = all + id;
    switch (b->op) {
    case CONST: return b->part[0];
    case POS: return n;
    case STATE: return s;
    case ROUND: return i;
    case IF: {
        int64_t x = body_value(all, b->part[0], n, s, i, steps), y = body_value(all, b->part[1], n, s, i, steps),
                z = body_value(all, b->part[2], n, s, i, steps);
        *steps += 1;
        return choose(x, y, z);
    }
    default: {
        int64_t x = body_value(all, b->part[0], n, s, i, steps), y = body_value(all, b->part[1], n, s, i, steps);
        *steps += 1;
        return two(b->op, x, y);
    }
    }
}

enum { TRIALS = 24 };

/* Loop bodies up to a cost, those with equal behaviour on fixed trials kept once. */
static void make_bodies(Table *t, int most_cost, int room) {
    t->bodies = calloc((size_t)room, sizeof(Body));
    int64_t *seen = malloc(sizeof(int64_t) * TRIALS * (size_t)room), v[TRIALS], none = 0;
    int64_t trial[TRIALS][3];
    uint64_t r = 88172645463325252ULL;
    for (int k = 0; k < TRIALS; k++)
        for (int j = 0; j < 3; j++) {
            r ^= r << 13; r ^= r >> 7; r ^= r << 17;
            trial[k][j] = j == 0 ? (int64_t)(r % 12) : j == 1 ? (int64_t)(r % 41) - 20 : (int64_t)(r % 9) + 1;
        }
#define TRY(OP, A, B, C, COST, OPER, HAS)                                                              \
    do {                                                                                               \
        if (t->body_count == room) goto end;                                                           \
        t->bodies[t->body_count] = (Body){{A, B, C}, (int16_t)(OP), (int16_t)(COST), (int16_t)(OPER),   \
                                          (int16_t)(HAS)};                                             \
        for (int q = 0; q < TRIALS; q++)                                                               \
            v[q] = body_value(t->bodies, t->body_count, trial[q][0], trial[q][1], trial[q][2], &none);  \
        int same = 0;                                                                                  \
        for (int q = 0; q < t->body_count && !same; q++) same = !memcmp(seen + TRIALS * q, v, sizeof v); \
        if (!same) { memcpy(seen + TRIALS * t->body_count, v, sizeof v); t->body_count++; }             \
    } while (0)
    TRY(STATE, 0, 0, 0, 1, 0, 1);
    TRY(ROUND, 0, 0, 0, 1, 0, 0);
    TRY(POS, 0, 0, 0, 1, 0, 0);
    for (int c = 1; c <= 2; c++) TRY(CONST, c, 0, 0, 1, 0, 0);
    for (int cost = 3; cost <= most_cost; cost++) {
        int known = t->body_count;
        for (int a = 0; a < known; a++)
            for (int b = 0; b < known; b++) {
                const Body *x = t->bodies + a, *y = t->bodies + b;
                if (x->cost + y->cost + 1 != cost) continue;
                for (int op = ADD; op <= MOD; op++) {
                    if ((op == ADD || op == MUL) && a > b) continue;
                    TRY(op, a, b, 0, cost, x->operations + y->operations + 1, x->has_state | y->has_state);
                }
            }
    }
end:
    free(seen);
}

typedef struct {
    int positions, most, shown, sequences, close_rows, most_cost, body_cost, body_room;
    int64_t budget;
    const int64_t *terms;      /* sequences x shown */
    const int32_t *from;       /* first position that counts, 0 to 2 */
    const int32_t *room;       /* hits to keep */
    const int32_t *price;      /* OPS */
    const int32_t *edge;       /* OPS x 3 x OPS */
    const int64_t *pieces;     /* values of learned pieces, pieces x positions */
    const int32_t *piece_price;
    int piece_count;
} Settings;

static int from_to(Table *t, int op, int cost, int *from) {
    if (cost < 1 || cost > t->done_cost) return 0;
    *from = t->start[op][cost];
    return t->start[op][cost + 1] - *from;
}

static void make_index(Table *t, Index *x, const Settings *s, int from, int length, int rows) {
    int count = 0;
    for (int k = 0; k < rows; k++) count += s->from[k] == from;
    x->from = from; x->length = length; x->rows = count;
    if (!count) return;
    int64_t room = 1024;
    while (room < 4LL * count) room *= 2;
    x->mask = room - 1;
    x->slots = malloc(sizeof(int32_t) * (size_t)room);
    x->next = malloc(sizeof(int32_t) * (size_t)rows);
    memset(x->slots, 255, sizeof(int32_t) * (size_t)room);
    for (int k = 0; k < rows; k++) {
        if (s->from[k] != from) continue;
        const int64_t *v = t->terms + (int64_t)k * t->shown + from;
        int64_t at = (int64_t)(mix(v, length) & (uint64_t)x->mask);
        while (x->slots[at] >= 0 &&
               memcmp(t->terms + (int64_t)x->slots[at] * t->shown + from, v, sizeof(int64_t) * (size_t)length))
            at = (at + 1) & x->mask;
        x->next[k] = x->slots[at];
        x->slots[at] = k;
    }
}

Table *table_build(const Settings *s) {
    Table *t = calloc(1, sizeof(Table));
    t->positions = s->positions; t->most = s->most; t->budget = s->budget;
    t->shown = s->shown; t->sequences = s->sequences; t->terms = s->terms; t->room = s->room;
    t->values = malloc(sizeof(int64_t) * (size_t)s->positions * (size_t)s->most);
    t->entries = malloc(sizeof(Entry) * (size_t)s->most);
    int64_t room = 1024;
    while (room < 2LL * s->most) room *= 2;
    t->slot_mask = room - 1;
    t->slots = malloc(sizeof(int32_t) * (size_t)room);
    memset(t->slots, 255, sizeof(int32_t) * (size_t)room);
    if (s->sequences) {
        t->kept = calloc((size_t)s->sequences, sizeof(int32_t));
        t->reach = calloc((size_t)s->sequences, sizeof(int32_t));
        for (int from = 0; from < OFFSETS; from++)
            make_index(t, t->index + from, s, from, s->shown - from, s->sequences);
        for (int k = 0; k < INDEXES - OFFSETS; k++)
            make_index(t, t->index + OFFSETS + k, s, 0, s->shown * (k + 2) / 4, s->close_rows);
    }
    for (int op = 0; op < OPS; op++) t->start[op] = calloc((size_t)s->most_cost + 3, sizeof(int));
    if (s->body_cost) make_bodies(t, s->body_cost, s->body_room);
    int n = s->positions;
    int64_t v[WIDTH];
#define EDGE(OP, SLOT, CHILD) s->edge[((OP)*3 + (SLOT)) * OPS + (CHILD)]
#define VALUE(ID) (t->values + (int64_t)(ID)*n)
    for (int cost = 1; cost <= s->most_cost; cost++) {
        for (int op = 0; op < OPS; op++) t->start[op][cost] = t->bucket_size[op];
        t->done_cost = cost - 1;
        if (cost == s->price[POS]) {
            for (int k = 0; k < n; k++) v[k] = k;
            if (!offer(t, v, POS, 0, 0, 0, cost)) goto full;
        }
        if (cost == s->price[CONST])
            for (int c = 0; c <= 2; c++) {
                for (int k = 0; k < n; k++) v[k] = c;
                if (!offer(t, v, CONST, c, 0, 0, cost)) goto full;
            }
        for (int p = 0; p < s->piece_count; p++)
            if (s->piece_price[p] == cost && !offer(t, s->pieces + (int64_t)p * n, PIECE, p, 0, 0, cost)) goto full;
        for (int op = ADD; op <= LOOP; op++) {
            int left = cost - s->price[op], parts = op <= MOD ? 2 : op == IF ? 3 : op == LOOP ? 2 : 1, i0, i1, i2;
            for (int ka = 0; ka < OPS; ka++) {
                int la = left - EDGE(op, 0, ka);
                if (parts == 1) {
                    int count = from_to(t, ka, la, &i0);
                    for (int x = 0; x < count; x++) {
                        int a = t->bucket[ka][i0 + x];
                        const int64_t *va = VALUE(a);
                        int64_t total = op == SUM ? 0 : 1;
                        for (int k = 0; k < n; k++) v[k] = total = two(op == SUM ? ADD : MUL, total, va[k]);
                        if (!offer(t, v, op, a, 0, 0, cost)) goto full;
                    }
                    continue;
                }
                for (int kb = 0; kb < OPS; kb++) {
                    int lb = la - EDGE(op, 1, kb);
                    if (op == LOOP) {
                        for (int q = 0; q < t->body_count; q++) {
                            const Body *b = t->bodies + q;
                            if (b->operations == 0 || !b->has_state) continue;
                            for (int ca = 1; ca < lb - b->cost; ca++) {
                                int na = from_to(t, ka, ca, &i0), nb = from_to(t, kb, lb - b->cost - ca, &i1);
                                for (int x = 0; x < na && nb; x++)
                                    for (int y = 0; y < nb; y++) {
                                        int a = t->bucket[ka][i0 + x], c = t->bucket[kb][i1 + y];
                                        const int64_t *va = VALUE(a), *vc = VALUE(c);
                                        int64_t used = 0;
                                        for (int k = 0; k < n; k++) {
                                            int64_t r = va[k], z = vc[k];
                                            if (BAD(r)) z = r;
                                            else if (!BAD(z) && r > 0 &&
                                                     (__int128)r * (b->operations + 1) > MOST_LOOP_STEPS) z = TOO_LONG;
                                            else for (int64_t i = 1; i <= r && !BAD(z); i++)
                                                z = body_value(t->bodies, q, k, z, i, &used);
                                            v[k] = z;
                                            if (k > 1 && BAD(z)) { for (; k < n; k++) v[k] = z; }
                                        }
                                        t->steps += used;
                                        if (!offer(t, v, op, q, a, c, cost)) goto full;
                                    }
                            }
                        }
                        continue;
                    }
                    if (parts == 2) {
                        for (int ca = 1; ca < lb; ca++) {
                            int na = from_to(t, ka, ca, &i0), nb = from_to(t, kb, lb - ca, &i1);
                            if (!nb) continue;
                            for (int x = 0; x < na; x++) {
                                int a = t->bucket[ka][i0 + x];
                                for (int y = 0; y < nb; y++) {
                                    int b = t->bucket[kb][i1 + y];
                                    if ((op == ADD || op == MUL) && a > b) continue;
                                    const int64_t *va = VALUE(a), *vb = VALUE(b);
                                    for (int k = 0; k < n; k++) v[k] = two(op, va[k], vb[k]);
                                    if (!offer(t, v, op, a, b, 0, cost)) goto full;
                                }
                            }
                        }
                        continue;
                    }
                    for (int kc = 0; kc < OPS; kc++) {
                        int lc = lb - EDGE(op, 2, kc);
                        for (int ca = 1; ca < lc - 1; ca++) {
                            int na = from_to(t, ka, ca, &i0);
                            if (!na) continue;
                            for (int cb = 1; cb < lc - ca; cb++) {
                                int nb = from_to(t, kb, cb, &i1), nc = from_to(t, kc, lc - ca - cb, &i2);
                                if (!nb || !nc) continue;
                                for (int x = 0; x < na; x++)
                                    for (int y = 0; y < nb; y++)
                                        for (int z = 0; z < nc; z++) {
                                            int a = t->bucket[ka][i0 + x], b = t->bucket[kb][i1 + y],
                                                c = t->bucket[kc][i2 + z];
                                            const int64_t *va = VALUE(a), *vb = VALUE(b), *vc = VALUE(c);
                                            for (int k = 0; k < n; k++) v[k] = choose(va[k], vb[k], vc[k]);
                                            if (!offer(t, v, op, a, b, c, cost)) goto full;
                                        }
                            }
                        }
                    }
                }
            }
        }
        for (int op = 0; op < OPS; op++) t->start[op][cost + 1] = t->bucket_size[op];
        t->done_cost = cost;
    }
full:
    return t;
}

void table_facts(const Table *t, int64_t *out) {
    out[0] = t->count; out[1] = t->hit_count; out[2] = t->steps; out[3] = t->done_cost; out[4] = t->body_count;
}
void table_hits(const Table *t, int32_t *out) {
    if (t->hit_count) memcpy(out, t->hits, sizeof(int32_t) * 2 * (size_t)t->hit_count);
}
void table_reach(const Table *t, int32_t *out) {
    if (t->sequences) memcpy(out, t->reach, sizeof(int32_t) * (size_t)t->sequences);
}
void table_entry(const Table *t, int id, int32_t *out) {
    for (int k = 0; k < 3; k++) out[k] = t->entries[id].part[k];
    out[3] = t->entries[id].op; out[4] = t->entries[id].cost;
}
void table_body(const Table *t, int id, int32_t *out) {
    for (int k = 0; k < 3; k++) out[k] = t->bodies[id].part[k];
    out[3] = t->bodies[id].op;
}
void table_values(const Table *t, int id, int64_t *out) {
    memcpy(out, t->values + (int64_t)id * t->positions, sizeof(int64_t) * (size_t)t->positions);
}
void table_free(Table *t) {
    for (int op = 0; op < OPS; op++) { free(t->bucket[op]); free(t->start[op]); }
    free(t->values); free(t->entries); free(t->slots); free(t->bodies); free(t->hits);
    for (int j = 0; j < INDEXES; j++) { free(t->index[j].slots); free(t->index[j].next); }
    free(t->reach); free(t->kept); free(t);
}

/* ---------------------------------------------------------------- longer linear recurrences
 *
 * a(n) = c1 a(n-1) + ... + ck a(n-k) [+ s] for k from 3 to 6. The weights are not guessed: they are solved from
 * the shown terms (elimination in floating point, then rounded and checked on whole numbers). Writes for every
 * sequence at most the shortest rule as a row of nine numbers: sequence, k, c1..c6, s. steps[0] counts the work.
 */
enum { LEAST_ORDER = 3, MOST_ORDER = 6, MOST_SHOWN = 32 };

static int solve_order(const int64_t *a, int shown, int order, int constant, int64_t reach, int64_t *weights) {
    int equations = shown - order, unknowns = order + constant, pivot_of[MOST_ORDER + 1], row = 0;
    double m[MOST_SHOWN][MOST_ORDER + 2];
    for (int e = 0; e < equations; e++) {
        for (int u = 0; u < order; u++) m[e][u] = (double)a[order + e - 1 - u];
        if (constant) m[e][order] = 1;
        m[e][unknowns] = (double)a[order + e];
    }
    for (int u = 0; u < unknowns; u++) {
        int best = -1;
        double most = 0, scale = 0;
        for (int e = 0; e < equations; e++) {
            double x = fabs(m[e][u]);
            if (x > scale) scale = x;
            if (e >= row && x > most) { most = x; best = e; }
        }
        pivot_of[u] = -1;
        if (best < 0 || most <= 1e-9 * (scale > 1 ? scale : 1)) continue; /* a free weight stays 0 */
        for (int c = 0; c <= unknowns; c++) { double t = m[row][c]; m[row][c] = m[best][c]; m[best][c] = t; }
        for (int e = 0; e < equations; e++) {
            if (e == row) continue;
            double factor = m[e][u] / m[row][u];
            for (int c = u; c <= unknowns; c++) m[e][c] -= factor * m[row][c];
        }
        pivot_of[u] = row++;
    }
    for (int u = 0; u <= MOST_ORDER; u++) weights[u] = 0;
    for (int u = 0; u < unknowns; u++) {
        if (pivot_of[u] < 0) continue;
        double x = m[pivot_of[u]][unknowns] / m[pivot_of[u]][u];
        if (!(fabs(x) <= (double)reach + 0.5)) return 0;
        weights[u < order ? u : MOST_ORDER] = llround(x);
    }
    for (int n = order; n < shown; n++) {
        __int128 value = weights[MOST_ORDER];
        for (int u = 0; u < order; u++) value += (__int128)weights[u] * a[n - 1 - u];
        if (value != a[n]) return 0;
    }
    return 1;
}

int longer_recurrences(const int64_t *terms, int sequences, int shown, int64_t reach, int spare, int64_t budget,
                       int64_t *out, int64_t *steps) {
    int rows = 0;
    steps[0] = 0;
    if (shown > MOST_SHOWN) return 0;
    for (int k = 0; k < sequences; k++) {
        const int64_t *a = terms + (int64_t)k * shown;
        int done = 0;
        for (int order = LEAST_ORDER; order <= MOST_ORDER && !done; order++)
            for (int constant = 0; constant < 2 && !done; constant++) {
                int equations = shown - order, unknowns = order + constant;
                if (equations < unknowns + spare) continue; /* too few terms left to prove the rule */
                int64_t cost = (int64_t)equations * unknowns * unknowns + (int64_t)equations * (order + 1);
                if (steps[0] + cost > budget) return rows;
                steps[0] += cost;
                int64_t weights[MOST_ORDER + 1];
                if (!solve_order(a, shown, order, constant, reach, weights)) continue;
                int64_t *row = out + 9 * (int64_t)rows++;
                row[0] = k; row[1] = order;
                for (int u = 0; u <= MOST_ORDER; u++) row[2 + u] = weights[u];
                done = 1;
            }
    }
    return rows;
}

/* Recurrences whose coefficients are polynomials in n: r(n) a(n) = p1(n) a(n-1) + ... + pk(n) a(n-k). The unknown
 * coefficients are found modulo a prime, turned back into small whole numbers and checked exactly on every shown term. */
#define PRIME 2147483647LL
#define MOST_UNKNOWNS 9

static int64_t power_mod(int64_t x, int64_t e) {
    int64_t r = 1;
    for (; e; e >>= 1, x = x * x % PRIME)
        if (e & 1) r = r * x % PRIME;
    return r;
}

/* x = top / bottom (mod PRIME) with both small; returns 0 when there is no such pair */
static int small_ratio(int64_t x, int64_t *top, int64_t *bottom) {
    int64_t r0 = PRIME, r1 = x, t0 = 0, t1 = 1;
    while (r1 > 32767) {
        int64_t q = r0 / r1, r = r0 - q * r1, t = t0 - q * t1;
        r0 = r1; r1 = r; t0 = t1; t1 = t;
    }
    if (t1 == 0 || llabs(t1) > 32767) return 0;
    *top = t1 < 0 ? -r1 : r1;
    *bottom = llabs(t1);
    return 1;
}

static int64_t common(int64_t a, int64_t b) {
    a = llabs(a); b = llabs(b);
    while (b) { int64_t r = a % b; a = b; b = r; }
    return a;
}

static int solve_polynomial(const int64_t *a, int shown, int order, int degree, int64_t reach, int64_t *weights) {
    int unknowns = (order + 1) * (degree + 1), equations = shown - order, rank = 0, free_at = -1;
    int64_t m[MOST_SHOWN][MOST_UNKNOWNS];
    int pivot_at[MOST_UNKNOWNS];
    for (int e = 0; e < equations; e++) {
        int n = e + order, c = 0;
        for (int i = 0; i <= order; i++) {
            int64_t value = a[n - i] % PRIME, factor = 1;
            value = i ? (PRIME - value) % PRIME : (value + PRIME) % PRIME;
            for (int d = 0; d <= degree; d++, factor *= n) m[e][c++] = value * factor % PRIME;
        }
    }
    for (int c = 0; c < unknowns; c++) {
        int p = rank;
        while (p < equations && !m[p][c]) p++;
        if (p == equations) {
            if (free_at >= 0) return 0; /* more than one rule fits: nothing is proven */
            free_at = c; pivot_at[c] = -1;
            continue;
        }
        for (int j = 0; j < unknowns; j++) { int64_t t = m[p][j]; m[p][j] = m[rank][j]; m[rank][j] = t; }
        int64_t inverse = power_mod(m[rank][c], PRIME - 2);
        for (int j = 0; j < unknowns; j++) m[rank][j] = m[rank][j] * inverse % PRIME;
        for (int i = 0; i < equations; i++) {
            int64_t f = m[i][c];
            if (i == rank || !f) continue;
            for (int j = 0; j < unknowns; j++) m[i][j] = (m[i][j] - f * m[rank][j] % PRIME + PRIME) % PRIME;
        }
        pivot_at[c] = rank++;
    }
    if (free_at < 0) return 0;
    int64_t top[MOST_UNKNOWNS], bottom[MOST_UNKNOWNS], whole = 1, shared = 0, sign = 0;
    for (int c = 0; c < unknowns; c++) {
        int64_t x = c == free_at ? 1 : pivot_at[c] < 0 ? 0 : (PRIME - m[pivot_at[c]][free_at]) % PRIME;
        if (!small_ratio(x, &top[c], &bottom[c])) return 0;
        whole = whole / common(whole, bottom[c]) * bottom[c];
        if (whole > 1000000) return 0;
    }
    for (int c = 0; c < unknowns; c++) {
        weights[c] = top[c] * (whole / bottom[c]);
        shared = common(shared, weights[c]);
    }
    for (int d = degree; d >= 0 && !sign; d--) sign = weights[d] > 0 ? 1 : weights[d] < 0 ? -1 : 0;
    if (!sign) return 0; /* the term itself does not appear */
    for (int c = 0; c < unknowns; c++) {
        weights[c] = weights[c] / shared * sign;
        if (llabs(weights[c]) > reach) return 0;
    }
    for (int n = order; n < shown; n++) {
        __int128 sum = 0;
        int64_t lead = 0;
        for (int i = 0, c = 0; i <= order; i++) {
            int64_t factor = 1, p = 0;
            for (int d = 0; d <= degree; d++, factor *= n) p += weights[c++] * factor;
            if (i == 0) lead = p;
            sum += (__int128)p * a[n - i] * (i ? -1 : 1);
        }
        if (!lead || sum) return 0;
    }
    return 1;
}

int polynomial_recurrences(const int64_t *terms, int sequences, int shown, int64_t reach, int spare, int64_t budget,
                           int64_t *out, int64_t *steps) {
    static const int shape[][2] = {{1, 1}, {1, 2}, {2, 1}, {3, 1}, {1, 3}, {2, 2}};
    int rows = 0;
    steps[0] = 0;
    if (shown > MOST_SHOWN) return 0;
    for (int k = 0; k < sequences; k++) {
        const int64_t *a = terms + (int64_t)k * shown;
        int small = 1;
        for (int n = 0; n < shown; n++) small &= a[n] > -(1LL << 62) && a[n] < (1LL << 62);
        for (int s = 0; s < 6 && small; s++) {
            int order = shape[s][0], degree = shape[s][1];
            int equations = shown - order, unknowns = (order + 1) * (degree + 1);
            if (equations < unknowns - 1 + spare) continue; /* too few terms left to prove the rule */
            int64_t cost = (int64_t)equations * unknowns * unknowns;
            if (steps[0] + cost > budget) return rows;
            steps[0] += cost;
            int64_t weights[MOST_UNKNOWNS] = {0};
            if (!solve_polynomial(a, shown, order, degree, reach, weights)) continue;
            int64_t *row = out + 12 * (int64_t)rows++;
            row[0] = k; row[1] = order; row[2] = degree;
            for (int c = 0; c < MOST_UNKNOWNS; c++) row[3 + c] = weights[c];
            break;
        }
    }
    return rows;
}


/* ---------------------------------------------------------------- short linear recurrences
 *
 * a(n) = p a(n-1) + q a(n-2) + r n + s with small whole p and q. For every sequence and every pair p, q the rest
 * must be a straight line with whole r and s. Writes rows of six numbers: sequence, p, q, r, s, first position
 * from which the rule holds (1 or 2). Returns the number of rows; steps[0] counts the work.
 */
int recurrences(const int64_t *terms, int sequences, int shown, int reach, int64_t most_rest, int per_sequence,
                int64_t budget, int64_t *out, int room, int64_t *steps) {
    int rows = 0;
    steps[0] = 0;
    for (int k = 0; k < sequences; k++) {
        const int64_t *a = terms + (int64_t)k * shown;
        int kept = 0;
        for (int weight = 0; weight <= 2 * reach && kept < per_sequence; weight++)
            for (int p = -weight; p <= weight && kept < per_sequence; p++) {
                if (p < -reach || p > reach) continue;
                int left = weight - abs(p);
                for (int side = 0; side < 2 && kept < per_sequence; side++) {
                    int q = side ? -left : left, from = q || side ? 2 : 1; /* without q the start may be free */
                    if (q < -reach || q > reach) continue;
                    if (steps[0] + 6 * shown > budget) return rows;
                    __int128 first = 0, slope = 0;
                    int good = 1;
                    for (int n = from; n < shown && good; n++) {
                        __int128 rest = (__int128)a[n] - (__int128)p * a[n - 1] - (q ? (__int128)q * a[n - 2] : 0);
                        steps[0] += 6;
                        if (n == from) first = rest;
                        else if (n == from + 1) slope = rest - first;
                        else good = rest == first + slope * (n - from);
                    }
                    __int128 s = first - slope * from;
                    const int64_t *last = out + 6 * (int64_t)(rows - 1);
                    if (left == 0 && side && kept && last[1] == p && last[2] == 0) continue; /* found from position 1 */
                    if (!good || slope > most_rest || slope < -most_rest || s > most_rest || s < -most_rest) continue;
                    if (rows == room) return rows;
                    int64_t *row = out + 6 * (int64_t)rows++;
                    row[0] = k; row[1] = p; row[2] = q; row[3] = (int64_t)slope; row[4] = (int64_t)s; row[5] = from;
                    kept++;
                }
            }
    }
    return rows;
}

/* ---------------------------------------------------------------- simplifying a sequence before looking it up
 *
 * A move takes something simple away from a sequence: with an operand s it turns a into a - s, s - a, a + s, a / s
 * (only when it divides without rest) or a * s. A plan is one or two moves. If the rest is found in the table, the
 * moves are undone around the found program. Operands are programs of their own and may use earlier terms.
 */
enum { MINUS, FROM, PLUS, OVER, TIMES };
enum { NEAR = 3 };

typedef struct {
    int32_t *slots[OFFSETS], *next[OFFSETS];
    int64_t mask;
    int length;
} Finder;

Finder *finder_build(const Table *t, int length) {
    Finder *f = calloc(1, sizeof(Finder));
    int64_t room = 1024;
    while (room < 2LL * t->count) room *= 2;
    f->mask = room - 1;
    f->length = length;
    for (int from = 0; from < OFFSETS; from++) {
        int32_t *slots = f->slots[from] = malloc(sizeof(int32_t) * (size_t)room);
        int32_t *next = f->next[from] = malloc(sizeof(int32_t) * (size_t)(t->count + 1));
        int32_t *last = malloc(sizeof(int32_t) * (size_t)room);
        memset(slots, 255, sizeof(int32_t) * (size_t)room);
        for (int k = 0; k < t->count; k++) {
            const int64_t *v = t->values + (int64_t)k * t->positions + from;
            int64_t at = (int64_t)(mix(v, length - from) & (uint64_t)f->mask);
            while (slots[at] >= 0 && memcmp(t->values + (int64_t)slots[at] * t->positions + from, v,
                                            sizeof(int64_t) * (size_t)(length - from)))
                at = (at + 1) & f->mask;
            next[k] = -1;
            if (slots[at] < 0) slots[at] = k;
            else next[last[at]] = k;   /* cheapest first */
            last[at] = k;
        }
        free(last);
    }
    return f;
}

void finder_free(Finder *f) {
    for (int from = 0; from < OFFSETS; from++) { free(f->slots[from]); free(f->next[from]); }
    free(f);
}

static int find(const Finder *f, const Table *t, const int64_t *v, int from) {
    int64_t at = (int64_t)(mix(v + from, f->length - from) & (uint64_t)f->mask);
    for (int k; (k = f->slots[from][at]) >= 0; at = (at + 1) & f->mask)
        if (!memcmp(t->values + (int64_t)k * t->positions + from, v + from,
                    sizeof(int64_t) * (size_t)(f->length - from))) return k;
    return -1;
}

/* One move; returns the first position from which the rest exists, or -1 when there is none in time. */
static int move(int kind, const int64_t *a, const int64_t *s, int count, int from, int64_t *rest) {
    while (from < count && BAD(s[from])) from++;
    if (from >= OFFSETS) return -1;
    for (int k = from; k < count; k++) {
        int64_t x = a[k], y = s[k], z;
        if (BAD(y) || (kind == TIMES && y == 0)) return -1;
        if (kind == OVER) {
            if (y == 0 ? x != 0 : x % y != 0) return -1;
            z = y == 0 ? 0 : x / y;
        } else z = two(kind == PLUS ? ADD : kind == TIMES ? MUL : SUB, kind == FROM ? y : x, kind == FROM ? x : y);
        if (BAD(z)) return -1;
        rest[k] = z;
    }
    return from;
}

/* Tries plans on every sequence. Operand j has its code at start[j]..start[j + 1] and the price price[j]; plan p is
 * four numbers: kind and operand of the first move, the same for the second (kind -1: none). For every sequence the
 * cheapest ``keep`` finds are kept as rows of four: price, plan, entry, first position. Plans are tried in the given
 * order until the budget is spent; tried[p] counts the sequences that plan p was tried on. */
int64_t simplify(const Table *t, const Finder *f, const int64_t *terms, int sequences, const int32_t *code,
                 const int32_t *start, const int32_t *price, int operands, const int32_t *plans, int plan_count,
                 int keep, int64_t budget, int32_t *found, int32_t *tried) {
    int n = f->length;
    int64_t steps = 0, *fixed = malloc(sizeof(int64_t) * (size_t)n * (size_t)(operands + 1));
    int64_t *own = malloc(sizeof(int64_t) * (size_t)n * (size_t)(operands + 1));
    char *uses = calloc((size_t)operands + 1, 1), *ready = malloc((size_t)operands + 1);
    for (int j = 0; j < operands; j++) {
        for (int k = start[j]; k < start[j + 1]; k += 2) {
            uses[j] |= code[k] == TERM || code[k] == FIRST;
            if (code[k] == LOOP) k += 2 + code[k + 1];
        }
        if (!uses[j]) steps += evaluate(code + start[j], start[j + 1] - start[j], n, terms, n, fixed + (int64_t)j * n);
    }
    for (int k = 0; k < sequences * keep * 4; k++) found[k] = -1;
    for (int s = 0; s < sequences; s++) {
        const int64_t *a = terms + (int64_t)s * n;
        int32_t *mine = found + (int64_t)s * keep * 4;
        int64_t limit = steps + (budget - steps) / (sequences - s); /* every sequence gets an equal part of what is left */
        memset(ready, 0, (size_t)operands);
        for (int p = 0; p < plan_count && steps < limit; p++) {
            const int32_t *plan = plans + 4 * (int64_t)p;
            int64_t rest[2][WIDTH];
            const int64_t *now = a;
            int from = 0, cost = 0;
            for (int m = 0; m < 2 && plan[2 * m] >= 0 && from >= 0; m++) {
                int j = plan[2 * m + 1];
                const int64_t *with = fixed + (int64_t)j * n;
                if (uses[j]) {
                    int64_t *mine_values = own + (int64_t)j * n;
                    if (!ready[j]) {
                        steps += evaluate(code + start[j], start[j + 1] - start[j], n, a, n, mine_values);
                        ready[j] = 1;
                    }
                    with = mine_values;
                }
                from = move(plan[2 * m], now, with, n, from, rest[m]);
                steps += n;
                now = rest[m];
                cost += price[j];
            }
            tried[p]++;
            if (from < 0) continue;
            int entry = find(f, t, now, from);
            for (int near = 0; entry >= 0 && near < NEAR; near++, entry = f->next[from][entry]) {
                int total = cost + t->entries[entry].cost;
                if (mine[4 * keep - 4] >= 0 && mine[4 * keep - 4] <= total) break;
                int place = keep - 1;
                while (place > 0 && (mine[4 * place - 4] < 0 || mine[4 * place - 4] > total)) {
                    memcpy(mine + 4 * place, mine + 4 * place - 4, 4 * sizeof(int32_t));
                    place--;
                }
                mine[4 * place] = total; mine[4 * place + 1] = p; mine[4 * place + 2] = entry; mine[4 * place + 3] = from;
            }
        }
    }
    free(fixed); free(own); free(uses); free(ready);
    return steps;
}

/* ---------------------------------------------------------------- meeting in the middle around found programs
 *
 * Forward: one operation on a program of the library: the program itself, its sum, its product, or a binary
 * operation with a small operand. Backward: one move takes a small operand or another library program away from
 * the sequence. Where the two meet, the moves give a program for the sequence. Values are those of the first
 * ``n`` positions; only programs without earlier terms take part, so values do not depend on the sequence.
 * Every computed row of values costs n steps.
 */
enum { SELF, AS_SUM, AS_PROD, PIECE_FIRST };
enum { FORMS = PIECE_FIRST + 8 };
static const int FORM_OP[8] = {ADD, SUB, MUL, DIV, MOD, SUB, DIV, MOD};
static const int FORM_FLIP[8] = {0, 0, 0, 0, 0, 1, 1, 1}; /* flipped: the small operand stands first */

typedef struct {
    uint64_t *keys, *codes; /* code: base << 24 | operand << 4 | form */
    int64_t mask, count, steps;
} Meet;

static int forward(int form, const int64_t *base, const int64_t *with, int n, int64_t *out) {
    int64_t total = form == AS_PROD ? 1 : 0;
    for (int k = 0; k < n; k++) {
        int64_t z;
        if (form == SELF) z = base[k];
        else if (form < PIECE_FIRST) z = total = two(form == AS_SUM ? ADD : MUL, total, base[k]);
        else {
            int f = form - PIECE_FIRST;
            z = two(FORM_OP[f], FORM_FLIP[f] ? with[k] : base[k], FORM_FLIP[f] ? base[k] : with[k]);
        }
        if (BAD(z)) return 0;
        out[k] = z;
    }
    return 1;
}

static void meet_put(Meet *m, uint64_t key, uint64_t code) {
    int64_t at = (int64_t)(key & (uint64_t)m->mask);
    while (m->codes[at] != UINT64_MAX) {
        if (m->keys[at] == key) return; /* the first, simplest way stays */
        at = (at + 1) & m->mask;
    }
    m->keys[at] = key;
    m->codes[at] = code;
    m->count++;
}

/* ``library`` and ``small`` hold n values a row, simplest first. The first ``bases`` rows take part with every
 * operation; ``chosen`` then names further single entries (base << 24 | operand << 4 | form), best first, whose base
 * may be any row. Stops when the budget is spent. */
Meet *meet_build(const int64_t *library, int bases, const int64_t *small, int operands, int n, const uint64_t *chosen,
                 int64_t chosen_count, int64_t budget) {
    Meet *m = calloc(1, sizeof(Meet));
    int64_t most = (int64_t)bases * (3 + 8 * (int64_t)operands), room = 1024;
    most += chosen_count;
    if (most > budget / n + 1) most = budget / n + 1;
    while (room < most + most / 2) room *= 2;
    m->mask = room - 1;
    m->keys = malloc(sizeof(uint64_t) * (size_t)room);
    m->codes = malloc(sizeof(uint64_t) * (size_t)room);
    memset(m->codes, 255, sizeof(uint64_t) * (size_t)room);
    int64_t out[WIDTH];
    /* all programs themselves first, then sums and products, then one operand after another */
    for (int form = SELF; form < PIECE_FIRST; form++)
        for (int b = 0; b < bases && m->steps + n <= budget; b++) {
            m->steps += n;
            if (forward(form, library + (int64_t)b * n, 0, n, out))
                meet_put(m, mix(out, n), (uint64_t)b << 24 | (uint64_t)form);
        }
    for (int j = 0; j < operands; j++)
        for (int b = 0; b < bases; b++)
            for (int form = PIECE_FIRST; form < FORMS && m->steps + n <= budget; form++) {
                m->steps += n;
                if (forward(form, library + (int64_t)b * n, small + (int64_t)j * n, n, out))
                    meet_put(m, mix(out, n), (uint64_t)b << 24 | (uint64_t)j << 4 | (uint64_t)form);
            }
    for (int64_t i = 0; i < chosen_count && m->steps + n <= budget; i++) {
        int b = (int)(chosen[i] >> 24), o = (int)(chosen[i] >> 4 & 0xFFFFF), form = (int)(chosen[i] & 15);
        m->steps += n;
        if (forward(form, library + (int64_t)b * n, small + (int64_t)o * n, n, out)) meet_put(m, mix(out, n), chosen[i]);
    }
    return m;
}

void meet_facts(const Meet *m, int64_t *out) { out[0] = m->count; out[1] = m->steps; }

void meet_free(Meet *m) {
    free(m->keys);
    free(m->codes);
    free(m);
}

/* For every sequence keeps up to ``keep`` finds, cheapest first, as rows of six: price, move (-1: none),
 * what was taken away (operand j, or operands + row of ``taken``), base, form, operand of the forward step.
 * Moves with small operands come first, then moves with the programs in ``taken``. Returns the steps used. */
int64_t meet_search(const Meet *m, const int64_t *terms, int sequences, const int64_t *library,
                    const int32_t *library_price, const int64_t *taken, int taken_count, const int32_t *taken_price,
                    const int64_t *small, int operands, const int32_t *small_price, int n, int keep, int64_t budget,
                    int32_t *found) {
    int64_t steps = 0, rest[WIDTH], check[WIDTH];
    for (int k = 0; k < sequences * keep * 6; k++) found[k] = -1;
    for (int s = 0; s < sequences; s++) {
        const int64_t *a = terms + (int64_t)s * n;
        int32_t *mine = found + (int64_t)s * keep * 6;
        int64_t limit = steps + (budget - steps) / (sequences - s);
        for (int j = -1; j < operands + taken_count && steps < limit; j++) {
            const int64_t *with = j < 0 ? 0 : j < operands ? small + (int64_t)j * n : taken + (int64_t)(j - operands) * n;
            int price = j < 0 ? 0 : j < operands ? small_price[j] : taken_price[j - operands];
            for (int kind = 0; kind < (j < 0 ? 1 : TIMES + 1) && steps < limit; kind++) {
                const int64_t *now = a;
                steps += n;
                if (j >= 0) {
                    if (move(kind, a, with, n, 0, rest) != 0) continue;
                    now = rest;
                }
                uint64_t key = mix(now, n);
                int64_t at = (int64_t)(key & (uint64_t)m->mask);
                while (m->codes[at] != UINT64_MAX && m->keys[at] != key) at = (at + 1) & m->mask;
                if (m->codes[at] == UINT64_MAX) continue;
                uint64_t code = m->codes[at];
                int b = (int)(code >> 24), o = (int)(code >> 4 & 0xFFFFF), form = (int)(code & 15);
                if (!forward(form, library + (int64_t)b * n, small + (int64_t)o * n, n, check) ||
                    memcmp(check, now, sizeof(int64_t) * (size_t)n))
                    continue;
                int total = price + library_price[b] + (form >= PIECE_FIRST ? small_price[o] + 1 : form != SELF);
                if (mine[6 * keep - 6] >= 0 && mine[6 * keep - 6] <= total) continue;
                int place = keep - 1;
                while (place > 0 && (mine[6 * place - 6] < 0 || mine[6 * place - 6] > total)) {
                    memcpy(mine + 6 * place, mine + 6 * place - 6, 6 * sizeof(int32_t));
                    place--;
                }
                int32_t *row = mine + 6 * place;
                row[0] = total; row[1] = j < 0 ? -1 : kind; row[2] = j; row[3] = b; row[4] = form; row[5] = o;
            }
        }
    }
    return steps;
}

/* A small network's arithmetic, so that a half can carry weights of its own. Every row is the sum of the vectors of
 * its names (an index of `vocabulary` means none) beside its numbers, then one hidden layer with GELU and one output.
 * Returns the number of multiply-adds, which the caller pays. */
int64_t net_score(const int32_t *names, int rows, int most, const float *vectors, int vocabulary, int width,
                  const float *numbers, int features, const float *first, const float *first_bias, int hidden,
                  const float *second, float second_bias, float *out) {
    int inputs = width + features;
    int64_t done = 0;
    float *x = malloc(sizeof(float) * (size_t)inputs);
    if (!x) return -1;
    for (int r = 0; r < rows; r++) {
        memset(x, 0, sizeof(float) * (size_t)width);
        for (int k = 0; k < most; k++) {
            int32_t name = names[(int64_t)r * most + k];
            if (name < 0 || name >= vocabulary) continue;
            for (int d = 0; d < width; d++) x[d] += vectors[(int64_t)name * width + d];
            done += width;
        }
        memcpy(x + width, numbers + (int64_t)r * features, sizeof(float) * (size_t)features);
        float total = second_bias;
        for (int h = 0; h < hidden; h++) {
            float sum = first_bias[h];
            for (int i = 0; i < inputs; i++) sum += first[(int64_t)h * inputs + i] * x[i];
            total += second[h] * 0.5f * sum * (1.0f + erff(sum * 0.70710678f));
        }
        done += (int64_t)hidden * inputs + hidden;
        out[r] = total;
    }
    free(x);
    return done;
}

typedef struct {
    float sum;
    int32_t first, second;
} Sum;

static int larger_sum(const void *a, const void *b) {
    const Sum *x = a, *y = b;
    if (x->sum != y->sum) return x->sum > y->sum ? -1 : 1;
    if (x->first != y->first) return x->first - y->first;
    return x->second - y->second;
}

/* The `keep` pairs with the largest a[i] + b[j], largest first. Returns how many were written. */
int64_t top_sums(const float *a, int n, const float *b, int m, int64_t keep, int32_t *pairs) {
    if (n <= 0 || m <= 0 || keep <= 0) return 0;
    float *sorted = malloc(sizeof(float) * (size_t)m);
    if (!sorted) return -1;
    memcpy(sorted, b, sizeof(float) * (size_t)m);
    float least_a = a[0], most_a = a[0], least_b = b[0], most_b = b[0];
    for (int i = 0; i < n; i++) least_a = a[i] < least_a ? a[i] : least_a, most_a = a[i] > most_a ? a[i] : most_a;
    for (int j = 0; j < m; j++) least_b = b[j] < least_b ? b[j] : least_b, most_b = b[j] > most_b ? b[j] : most_b;
    for (int j = 1; j < m; j++) { /* insertion sort, largest first; m is small */
        float v = sorted[j];
        int k = j - 1;
        while (k >= 0 && sorted[k] < v) sorted[k + 1] = sorted[k], k--;
        sorted[k + 1] = v;
    }
    float low = least_a + least_b, high = most_a + most_b;
    for (int turn = 0; turn < 40; turn++) { /* the largest threshold that still leaves `keep` pairs */
        float t = low + (high - low) / 2;
        int64_t count = 0;
        for (int i = 0; i < n && count < keep; i++) {
            int from = 0, to = m;
            while (from < to) {
                int mid = (from + to) / 2;
                if (a[i] + sorted[mid] >= t) from = mid + 1;
                else to = mid;
            }
            count += from;
        }
        if (count >= keep) low = t;
        else high = t;
    }
    int64_t many = 0;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++) many += a[i] + b[j] >= low;
    Sum *found = malloc(sizeof(Sum) * (size_t)(many ? many : 1));
    if (!found) { free(sorted); return -1; }
    int64_t k = 0;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++)
            if (a[i] + b[j] >= low) found[k++] = (Sum){a[i] + b[j], i, j};
    qsort(found, (size_t)many, sizeof(Sum), larger_sum);
    int64_t written = many < keep ? many : keep;
    for (int64_t w = 0; w < written; w++) pairs[2 * w] = found[w].first, pairs[2 * w + 1] = found[w].second;
    free(found);
    free(sorted);
    return written;
}
