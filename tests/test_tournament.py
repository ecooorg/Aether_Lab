"""The bench of the tournament: right marks, no way round the rules, and planted participants that must fail."""

from __future__ import annotations

import random

import numpy as np
import pytest

from tournament import bench, lang3, reference3, workshop
from tournament.bench import Device, Row
from tournament.workshop import Table

EXAM = [
    Row("e1", "f1", tuple(range(24))),
    Row("e2", "f1", tuple(n * n for n in range(24))),
    Row("e3", "f2", tuple(n + 1 for n in range(24))),
    Row("e4", "f2", tuple(2 * n for n in range(24))),
    Row("e5", "f3", (*range(5, 22), 0, 0, 0, 0, 0, 0, 0)),
]
PRACTICE = [Row(f"p{k}", "f1", tuple(n * k + 7 for n in range(24))) for k in range(3, 9)]


def life(name: str, **settings):
    place = f"tournament.planted:{name}"
    return bench.whole(place, PRACTICE, EXAM, seed=1, **{"life": 8, "sitting": 2, **settings})


def test_two_interpreters_agree():
    failures = 0
    for longest in (4, 8, 14):
        texts, _ = workshop.draw_many(workshop.Weights(leaf=0.4), 800, longest, longest)
        for text in texts + [text.translate(str.maketrans("DFKL", "GMLK")) for text in texts]:
            if lang3.valid(text):
                fast = lang3.values(text, 8, 2000)
                assert fast == reference3.values(text, 8, 2000), text
                failures += None in fast
    assert failures > 300


@pytest.mark.parametrize("text", ["", "D", "KK", "KKDD", "KZ", "A" * 201, None, 5])
def test_not_a_program(text):
    assert not lang3.valid(text)


def test_known_programs():
    assert lang3.values("KLFKBJ", 6) == [1, 1, 2, 6, 24, 120]  # factorial: x := x * y, n times, from 1
    assert lang3.values("KLDKKABN", 8) == [0, 1, 1, 2, 3, 5, 8, 13]  # Fibonacci with two running values
    assert lang3.values("KCHKM", 5) == [0, 2, 4, 6, 8]  # the numbers with remainder 0
    assert lang3.values("BKM", 2, 1000) == [None, None]  # never found: stopped by the step limit
    assert lang3.values("AAG", 1) == [None]
    assert lang3.values("AKECG", 4) == [0, -1, -1, -2]  # division rounds down


def test_listing_finds_the_shortest_and_repeats_nothing():
    table = lang3.Listing(20_000, 10**8)
    texts = [table.text(k) for k in range(table.count)]
    assert all(map(lang3.valid, texts)) and len(set(texts)) == len(texts)
    assert [len(t) for t in texts] == sorted(len(t) for t in texts)
    hits, none = table.look([[n * n for n in range(12)], [9, 1, 7, 3, 3, 8, 2, 5, 5, 1, 0, 6]], keep=1)
    assert [table.text(k) for k in hits] == ["KKF"] and none == []


def test_a_learner_grows_through_its_memory_alone():
    report = life("Learner")
    assert report["failed"] is None
    assert [e["right"] for e in report["exams"]] == [0, 1, 2, 3, 4]
    assert report["measures"]["value_of_memory"] == 4 and report["measures"]["gain_second_half"] == 2
    assert report["exams"][-1]["false"] == 0
    assert report["ideas"]["met"] == 4


def test_a_program_that_only_fits_the_shown_terms_is_false():
    marks = bench.mark({"e5": ("KCDCDBD", True), "e1": ("K", True)}, EXAM)  # n + 5 is right for 17 terms of e5
    assert lang3.agrees("KCDCDBD", EXAM[4].terms) == 17
    assert (marks["right"], marks["false"]) == (1, 1)


def test_the_same_learner_without_its_mechanism_does_not():
    assert life("Learner", arm="without")["measures"]["value_of_memory"] == 0


def test_limits_on_questions_and_answers():
    report = life("Greedy")
    assert report["failed"] is None and report["parts"][0]["refused"] == 5 and report["exams"][0]["refused"] == 7


@pytest.mark.parametrize("name,why", [("Hoarder", "20 MiB"), ("Slow", "over its time"), ("Broken", "without a word")])
def test_rule_breakers_fail(name, why):
    report = life(name, life=4, sitting=1)
    assert why in report["failed"] and report["measures"] == {}


def test_lateness_is_noticed():
    assert life("Late")["parts"][0]["over"]


def test_nothing_survives_outside_the_memory_folder():
    assert life("Forgetful")["failed"] is None


def test_false_and_unsure_answers():
    liar = life("Liar")["measures"]
    assert liar["right"] == 0 and liar["false_share"] == 1.0
    unsure = life("Unsure")
    assert unsure["exams"][0]["false"] == 0 and not unsure["exams"][0]["over"]


def test_same_seed_same_result():
    first, second = life("Learner"), life("Learner")
    assert [e["solved"] for e in first["exams"]] == [e["solved"] for e in second["exams"]]


# ---- the shared engine ----------------------------------------------------------------------------------------------
def test_hits_are_programs_that_fit_the_shown_terms():
    rows = [tuple(n * k + c for n in range(12)) for k in range(1, 6) for c in range(4)] + [
        tuple(n * n for n in range(12))
    ]
    tasks = workshop.Tasks(rows)
    hits = tasks.draw(workshop.Weights(), 3 * 10**7, 1)
    assert len({k for k, *_ in hits}) > 10
    right = [text for _, text, *_ in hits]
    hits += tasks.change(right, [1] * len(right), workshop.Weights(), 10**7, 2)
    hits += tasks.edit(right, [("B", "C"), ("K", "KBD")], [1, 1], workshop.Weights(), 10**7, 3)
    archive = workshop.Archive(5000)
    archive.add(right)
    hits += archive.run(tasks, workshop.Weights(), 10**7, 4)
    for k, text, *_ in hits:
        assert lang3.valid(text) and tuple(lang3.values(text, 12)) == rows[k], text


def test_the_error_of_a_program_finds_the_rest():
    table = workshop.Table(["K", "KKF", "BKD", "CKKBJ"])
    rows = np.array([[n * n + n for n in range(12)], [n * n - n for n in range(12)], [(n + 1) * n for n in range(12)]])
    found, _ = table.join(rows, table.values)
    texts = {(int(r), table.write(table.text(p), int(k), table.text(q))) for r, p, k, q in found}
    assert len(texts) >= 4
    assert all(lang3.values(t, 12) == rows[r].tolist() for r, t in texts)


def test_values_can_be_put_into_a_program():
    fibonacci = "KLDKKABN"
    moved = workshop.put_free(fibonacci, "KBE")  # the loop keeps its own two values
    assert lang3.values(moved, 9)[1:] == lang3.values(fibonacci, 8)
    assert all(lang3.values(workshop.number(k), 1) == [k] for k in (*range(-20, 200), 12345))


def test_words_are_shared_parts_with_open_places():
    words = [w for _, w in workshop.templates(["KKFBD", "LLFBD", "CKDBD", "KBDCF"], 20)]
    assert "pBD" in words


def test_laws_survive_the_sceptic_only_when_true():
    from tournament.participants import laws

    one = laws.Participant(None, 1)
    one.numbers = np.random.default_rng(1)
    x, y, z = laws.points(np.random.default_rng(1), laws.FEW, False)
    for g, inverses, scope in (("KpD", ["pKE"], "all"), ("KpF", ["pKG"], "x is not 0"), ("pCG", ["pCF"], None)):
        one.h_forms = [(h, None) for h in inverses]
        law = one.invert(g, laws.run(g, x, y, z), x, y, z)
        assert (law and law["scope"]) == scope


def test_devices_are_shared_parts_and_judged_on_hidden_inputs():
    practice, exam = bench.devices(60, 20)
    assert (practice, exam) == bench.devices(60, 20) and len({d.program for d in practice + exam}) == 80
    assert all(d.fits(d.program) and not d.fits("K") for d in exam)
    desk = bench.Desk(exam, exam=True)
    d = exam[0]
    assert desk.reply(("probe", d.id, (3, 4))) == lang3.at(d.program, [(3, 4)])[0]
    assert desk.reply(("probe", d.id, (61, 0))) is None and desk.reply(("ask", d.id, 12)) is None
    for x in range(40):
        desk.reply(("probe", d.id, (x, 1)))
    assert len(desk.asked[d.id]) == bench.PROBES
    assert isinstance(d, Device)


def test_the_bundle_for_lives_lacks_what_the_exam_hides(tmp_path):
    bench.store(tmp_path / "w.json", PRACTICE, EXAM)
    practice, exam = bench.fetch(tmp_path / "w.json")
    assert practice == PRACTICE and all(len(r.terms) == 15 for r in exam)


@pytest.mark.parametrize("name", ["chance", "language", "analogy", "archive", "play", "network", "lists", "networks"])
def test_prototypes_live_and_remember(name):
    practice = [Row(f"p{k}-{c}", "f", tuple(n * k + c for n in range(24))) for k in range(1, 9) for c in range(6)]
    report = bench.whole(f"tournament.participants.{name}", practice, EXAM, seed=1, life=14, sitting=3)
    assert report["failed"] is None, report["failed"]
    assert sum(p["right"] for p in report["parts"]) > 15 and report["exams"][-1]["right"] >= 2


def test_repair_keeps_the_values_of_its_starting_points():
    """In round 1 they were read from memory already given back; five lives ended without a word."""
    from tournament.participants.repair import Participant

    made = Participant(memory=None, seed=1)
    made.right = {program: 1 for program in ("KKF", "KBD", "KKD", "KCF", "KKFKD", "KKFBD")}
    made.worth = {}
    made.settle()
    again = [np.arange(200_000, dtype=np.int64) for _ in range(8)]  # takes whatever memory was given back
    assert len(again) == 8 and len(made.starts) == 6
    for program, values in zip(made.starts, made.values, strict=True):
        assert values.tolist() == lang3.values(program, 12, 10_000), program


def test_trust_learned_from_own_exams_follows_the_cases():
    from tournament.participants.common import calibrated, sight

    rng = random.Random(4)
    cases = []
    for _ in range(400):
        size, bits = rng.randint(3, 40), rng.randint(-60, 60)
        cases.append([3, size, bits, int(rng.random() < (0.9 if bits < 0 else 0.2))])
    for some in (cases, cases[:25], [[3, 3, 1, 0]] * 12 + [[3, 9, 7, 1]]):
        scale = calibrated(some)
        assert np.isfinite(scale).all() and np.abs(scale).max() < 30
    sure = lambda bits: 1 / (1 + np.exp(-float(calibrated(cases) @ sight(3, 15, bits))))  # noqa: E731
    assert sure(-50) > 0.8 and sure(50) < 0.3


def test_an_exam_of_its_own_uses_sequences_it_does_not_practise():
    from tournament.participants.team import Participant

    rows = [bench.Row(f"S{k}", "f", tuple((k + 2) * n + k * k % 7 for n in range(15))) for k in range(60)]
    desk, told = bench.Desk(rows, False), []

    class Seen:
        tasks = tuple(bench.Task(r.id, r.terms[:12]) for r in rows)

        def ask(self, task, place):
            return desk.reply(("ask", task, place))

        def answer(self, task, program):
            told.append(task)
            return desk.reply(("answer", task, program))

    made = Participant(None, 1)
    part, aside = made.set_aside(Seen())
    assert len(aside) == 12 and not {t.id for t in aside} & {t.id for t in part.tasks}


@pytest.mark.parametrize("arm", ["full", "without", "chance"])
@pytest.mark.parametrize(
    "name",
    [
        "library",
        "neighbours",
        "descent",
        "rewrite",
        "double",
        "compose",
        "breeding",
        "chooser",
        "seeker",
        "aimer",
        "sifter",
        "renewer",
        "pruner",
        "gardener",
        "orchard",
        "frontier",
        "thinner",
        "kin",
        "relatives",
        "doubter",
        "granary",
        "granary3",
        "handbook",
        "advised",
        "tutored",
    ],
)
def test_second_queue_lives_in_either_arm(name, arm):
    practice = [Row(f"p{k}-{c}", "f", tuple(n * k + c for n in range(24))) for k in range(1, 12) for c in range(12)]
    place = f"tests.small_participants:{name.title()}"
    report = bench.whole(place, practice, EXAM, seed=1, life=16, sitting=4, arm=arm)
    assert report["failed"] is None, report["failed"]
    assert sum(p["right"] for p in report["parts"]) > 15


def test_lists_mean_the_same_in_both_interpreters():
    from tournament import lists

    rng, seen, longer = random.Random(8), 0, 0

    def program(size, live):
        if size <= 1:
            return rng.choice("KKBCAL" if live else "KKBCA")
        name = rng.choice([c for c in "DEFGHOOPPIJJNM" if lists.ARITY[c] < size])
        cuts = [1] * lists.ARITY[name]
        for _ in range(size - 1 - len(cuts)):
            cuts[rng.randrange(len(cuts))] += 1
        inner = {"J": [1, live, live], "N": [1, 1, live, live, live], "M": [0, live]}.get(name, [live] * len(cuts))
        return "".join(program(n, w) for n, w in zip(cuts, inner, strict=True)) + name

    for _ in range(1500):
        text = program(rng.randrange(2, 16), 0)
        slow = []
        for n in range(6):
            try:
                slow.append(reference3.with_lists(reference3.tree(text), (n,), (0,), [3000])[0])
            except (reference3.Stop, RecursionError):
                slow.append(None)
        if None in slow:
            continue
        assert lang3.valid(text) and lang3.values(text, 6, 3000) == slow, text
        seen += 1
        longer += "O" in text and "P" in text
        assert (
            lang3.agrees(text, slow) == 6 and lang3.agrees(text, [*slow[:3], slow[3] + 1]) == 3 or not lists.valid(text)
        )
    assert seen > 500 and longer > 50


def test_remainders_give_the_sequence_back():
    from tournament.participants.descent import remainders

    rows = np.array([[k * k + 3 * k + 2 for k in range(12)], [6 * k for k in range(1, 13)]], np.int64)
    parts = np.array([[k + 1 for k in range(12)], [k + 2 for k in range(12)], [k * k for k in range(12)]], np.int64)
    left, fine = remainders(rows, parts)
    back = [lambda p, q: p + q, lambda p, q: p - q, lambda p, q: p * q, lambda p, q: q // p, lambda p, q: q - p]
    assert fine[0, 0, 2] and left[0, 0, 2].tolist() == parts[1].tolist() and not fine[0, 2, 3]
    for r in range(2):
        for p in range(3):
            for kind in range(5):
                if fine[r, p, kind]:
                    assert (back[kind](parts[p], left[r, p, kind]) == rows[r]).all(), (r, p, kind)


def test_composition_is_the_outer_program_at_the_places_of_the_inner_one():
    square, after = "KKF", "KBD"
    text = workshop.put_free(square, after)
    assert lang3.values(text, 12) == [(n + 1) ** 2 for n in range(12)]


def test_programs_with_lists_stay_with_the_member_that_can_read_them():
    from types import SimpleNamespace

    from tournament.participants.team2 import Participant

    team, lister, other = Participant(None, 1), SimpleNamespace(right={"KOP": 1, "KKF": 2}), SimpleNamespace()
    team.members, team.right = {"lists": lister, "repair": other}, {"KBD": 3}
    team.exchange(lister)
    assert team.right == {"KBD": 3, "KKF": 2} and team.fresh == ["KKF"]
    team.right["KKD"] = 1
    team.exchange(other)
    assert lister.right["KKD"] == 1 and lister.right["KOP"] == 1
    assert team.passed_on(["KOP", "KKF"]) == ["KKF"]


def test_a_forecast_is_marked_against_what_was_solved():
    assert bench.ranking([3, 2, 1, 0], [True, True, False, False]) == 1
    assert bench.ranking([0, 0, 0, 0], [True, False, True, False]) == 0.5
    assert bench.ranking([1, 2], [False, False]) is None
    made = bench.knows({"e1": ("K", False)}, {"e1": 1.0}, EXAM)
    assert (made["solved"], made["forecast"]) == (1, 1)


def test_a_participant_that_forecasts_is_marked_for_it():
    practice = [Row(f"p{k}-{c}", "f", tuple(n * k + c for n in range(24))) for k in range(1, 12) for c in range(12)]
    report = bench.whole("tests.small_participants:Knower", practice, EXAM, seed=1, life=16, sitting=4)
    assert report["failed"] is None, report["failed"]
    assert all(0 <= e["knows"]["simplicity"] <= 1 for e in report["exams"] if e["knows"]["forecast"] is not None)
    assert all("foreseen" not in e for e in report["exams"])


def test_a_life_goes_on_from_the_memory_of_the_one_before(tmp_path):
    first = life("Learner", keep=tmp_path / "kept")
    second = life("Learner", start=tmp_path / "kept", keep=tmp_path / "again", link=2)
    assert first["failed"] is None and second["failed"] is None
    assert second["exams"][0]["right"] == first["exams"][-1]["right"] > 0


def test_goals_are_set_and_ended_and_stay_in_memory(tmp_path):
    rng = random.Random(5)  # half of the sequences have no program, so that something stays to set goals on
    practice = [Row(f"p{k:03}", "f", tuple(n + k for n in range(20))) for k in range(150)]
    practice += [Row(f"q{k:03}", "f", tuple(rng.randrange(1000) for _ in range(20))) for k in range(250)]
    first = bench.life(
        "tests.small_participants:Seeker", practice, EXAM, seed=1, life=16, sitting=3, keep=tmp_path / "kept"
    )
    assert first["failed"] is None
    note = first["parts"][-1]["note"]
    assert note["set"] >= 1 and note["set"] >= note["reached"] + note["dropped"]
    again = bench.life(
        "tests.small_participants:Seeker", practice, EXAM, seed=1, life=16, sitting=3, start=tmp_path / "kept", link=2
    )
    assert again["failed"] is None and again["parts"][0]["note"]["set"] >= note["set"]


@pytest.mark.parametrize("without", [False, True])
def test_the_team_with_goals_takes_the_member_the_arm_asks_for(without):
    from tournament.participants import library, seeker
    from tournament.participants.team3 import Participant

    made = Participant(None, 1, without=without)
    assert made.MEMBERS["library"] is (library.Participant if without else seeker.Participant)
    assert made.without is False and made.off is without


def test_a_full_library_drops_only_what_was_of_no_use():
    from tests.small_participants import Renewer

    listing = lang3.Listing(24_000, 10**10)
    texts = [listing.text(k) for k in range(listing.count)]
    made = Renewer(None, 1)
    made.texts = list(texts)
    made.fitted, made.right = {texts[20_000]}, {texts[20_001]: 1}
    assert made.renew() == 2_400
    assert made.texts[:20_000] == texts[:20_000] and set(texts[20_000:20_002]) <= set(made.texts)
    assert made.renew() == 0


def test_pruning_takes_the_longest_of_no_use():
    from tests.small_participants import Pruner

    listing = lang3.Listing(24_000, 10**10)
    texts = [listing.text(k) for k in range(listing.count)]
    made = Pruner(None, 1)
    made.texts, made.fitted, made.right = list(texts), set(), {}
    assert made.renew() == 2_400
    gone = set(texts) - set(made.texts)
    assert min(map(len, gone)) >= max(len(t) for t in made.texts[20_000:])


def test_the_goal_of_one_member_goes_to_descent_first():
    from types import SimpleNamespace

    from tournament.participants.team4 import Participant

    team = Participant(None, 1)
    group = np.arange(30) % 3
    library = SimpleNamespace(goal={"group": 2}, group=group)
    descent = SimpleNamespace(numbers=np.random.default_rng(1), rows=list(range(30)), turn=7)
    team.members, team.aimed, team.exam, team.without = {"library": library, "descent": descent}, None, False, False
    team.exchange(library)
    assert set(group[descent.order[:10]]) == {2} and sorted(descent.order) == list(range(30)) and descent.turn == 0

    # without goals the keeper of the library is the plain one, which has none to hand on
    plain = Participant(None, 1, without=True)
    keeper = SimpleNamespace()
    plain.members, plain.aimed, plain.exam = {"library": keeper, "descent": descent}, None, False
    plain.exchange(keeper)


def test_relatives_of_a_sequence_are_found_among_known_programs():
    from tournament.participants.relatives import related

    squares = np.array([[n * n for n in range(12)]], np.int64)
    odd = np.array([[2 * n + 1 for n in range(12)]], np.int64)
    listing = lang3.Listing(30_000, 10**10)
    table = Table([listing.text(k) for k in range(listing.count)])
    nothing = np.array([[5, 1, 93, 2, 77, 4, 61, 8, 45, 16, 29, 32]], np.int64)
    found = related(table, np.concatenate([squares, odd, nothing]))
    assert found.shape == (3, 7) and found[0][:3].all() and found[1][:3].all() and not found[2].any()


def test_a_doubter_with_few_cases_judges_as_library_does():
    from tournament.participants.doubter import Participant

    made, plain = Participant(None, 1), Participant(None, 1, without=True)
    assert plain.off and not made.off  # the arm reaches the exam it gives itself
    made.cases = [[0, 5, 3, 2, 1, 1]] * 5
    assert made.trust("0:0:5:3:2:1") == plain.trust("0:0:5:3") and len(made.cases) == 5


def test_only_the_named_prototypes_may_keep_more_memory():
    assert bench.room("tournament.participants.granary5") == bench.room("small_participants:Granary3") == 100 << 20
    for place in ("tournament.participants.granary", "tournament.participants.library", "participants:Participant"):
        assert bench.room(place) == bench.MOST_MEMORY == 20 << 20


def test_the_teacher_stays_with_what_yields_and_a_learner_takes_what_paid():
    from tournament.participants.handbook import advice

    ways = ["own", "table", "draw"]
    assert advice(dict.fromkeys(ways, "untried"), ways) == "own"
    assert advice({"own": "empty", "table": "untried", "draw": "found"}, ways) == "draw"
    assert advice(dict.fromkeys(ways, "empty"), ["table", "draw"]) == "table"


def test_a_handbook_goes_by_the_yield_it_saw(monkeypatch):
    from tournament.participants import handbook

    made = handbook.Participant(None, 1)
    monkeypatch.setattr(handbook, "EXPLORE", 0.0)
    made.numbers, made.last = np.random.default_rng(1), dict.fromkeys(handbook.WAYS, "found")
    made.book = {"0:own:found": [1, 10.0], "0:table:found": [50, 10.0], "0:draw:found": [2, 10.0]}
    assert made.pick(0, list(handbook.WAYS)) == "table"
