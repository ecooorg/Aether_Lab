/* Fast interpreter and shared table for the language of programs.
 *
 * Written separately from reference.py; both must give equal values, reasons and step counts.
 * A program arrives as numbers in postfix order (see engine.py). No text is read here.
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define LARGEST 1000000000000LL
#define MOST_LOOP_STEPS 10000
#define TOO_BIG (INT64_MIN + 1)
#define TOO_LONG (INT64_MIN + 2)
#define NO_TERM (INT64_MIN + 3)
#define ZERO_DIVISION (INT64_MIN + 4)
#define BAD(x) ((x) < -LARGEST)

enum { CONST, POS, STATE, ROUND, TERM, FIRST, ADD, SUB, MUL, DIV, MOD, IF, SUM, PROD, LOOP, OPS };
enum { STACK = 256, WIDTH = 64, LEVELS = 3 };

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
    int shown, sequences, per_sequence;
    const int64_t *terms;
    int32_t *seen_slots[LEVELS]; /* first sequence with this start, for starts of three lengths */
    int32_t *seen_next[LEVELS];
    int length[LEVELS];
    int64_t seen_mask;
    int32_t *reach;            /* longest of the three starts met by any program */
    int32_t *kept;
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
    for (int level = 0; t->sequences && level < LEVELS; level++) {
        int length = t->length[level];
        int32_t *slots = t->seen_slots[level], *next = t->seen_next[level];
        int64_t at = (int64_t)(mix(v, length) & (uint64_t)t->seen_mask);
        while (slots[at] >= 0) {
            int s = slots[at];
            if (!memcmp(t->terms + (int64_t)s * t->shown, v, sizeof(int64_t) * (size_t)length)) {
                for (; s >= 0; s = next[s]) {
                    if (t->reach[s] < length) t->reach[s] = length;
                    if (length == t->shown && t->kept[s] < t->per_sequence) { t->kept[s]++; add_hit(t, s, id); }
                }
                break;
            }
            at = (at + 1) & t->seen_mask;
        }
        if (slots[at] < 0) break; /* no sequence begins like this, so none has a longer start in common */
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
    int positions, most, shown, sequences, per_sequence, most_cost, body_cost, body_room;
    int64_t budget;
    const int64_t *terms;      /* sequences x shown */
    const int32_t *price;      /* OPS */
    const int32_t *edge;       /* OPS x 3 x OPS */
} Settings;

static int from_to(Table *t, int op, int cost, int *from) {
    if (cost < 1 || cost > t->done_cost) return 0;
    *from = t->start[op][cost];
    return t->start[op][cost + 1] - *from;
}

Table *table_build(const Settings *s) {
    Table *t = calloc(1, sizeof(Table));
    t->positions = s->positions; t->most = s->most; t->budget = s->budget;
    t->shown = s->shown; t->sequences = s->sequences; t->per_sequence = s->per_sequence; t->terms = s->terms;
    t->values = malloc(sizeof(int64_t) * (size_t)s->positions * (size_t)s->most);
    t->entries = malloc(sizeof(Entry) * (size_t)s->most);
    int64_t room = 1024;
    while (room < 2LL * s->most) room *= 2;
    t->slot_mask = room - 1;
    t->slots = malloc(sizeof(int32_t) * (size_t)room);
    memset(t->slots, 255, sizeof(int32_t) * (size_t)room);
    if (s->sequences) {
        room = 1024;
        while (room < 4LL * s->sequences) room *= 2;
        t->seen_mask = room - 1;
        t->kept = calloc((size_t)s->sequences, sizeof(int32_t));
        t->reach = calloc((size_t)s->sequences, sizeof(int32_t));
        for (int level = 0; level < LEVELS; level++) {
            int length = t->length[level] = level == 2 ? s->shown : s->shown * (level + 2) / 4;
            int32_t *slots = t->seen_slots[level] = malloc(sizeof(int32_t) * (size_t)room);
            int32_t *next = t->seen_next[level] = malloc(sizeof(int32_t) * (size_t)s->sequences);
            memset(slots, 255, sizeof(int32_t) * (size_t)room);
            for (int k = 0; k < s->sequences; k++) {
                const int64_t *v = s->terms + (int64_t)k * s->shown;
                int64_t at = (int64_t)(mix(v, length) & (uint64_t)t->seen_mask);
                while (slots[at] >= 0 &&
                       memcmp(s->terms + (int64_t)slots[at] * s->shown, v, sizeof(int64_t) * (size_t)length))
                    at = (at + 1) & t->seen_mask;
                next[k] = slots[at];
                slots[at] = k;
            }
        }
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
        for (int op = ADD; op < OPS; op++) {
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
    for (int level = 0; level < LEVELS; level++) { free(t->seen_slots[level]); free(t->seen_next[level]); }
    free(t->reach); free(t->kept); free(t);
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
