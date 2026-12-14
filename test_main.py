import itertools
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd-kit")


def brute(n, edges):
    for k in range(n + 1):
        for comb in itertools.combinations(range(n), k):
            s = set(comb)
            if all(u in s or v in s for u, v in edges):
                return k
    return n


def run_batch(text):
    """Run main.py the graded way: /input/<id>.in -> /output/<id>.out via env override dirs."""
    with tempfile.TemporaryDirectory() as td:
        inp = os.path.join(td, "input")
        out = os.path.join(td, "output")
        os.makedirs(inp)
        os.makedirs(out)
        with open(os.path.join(inp, "t1.in"), "w") as f:
            f.write(text)
        env = dict(os.environ, VC_INPUT_DIR=inp, VC_OUTPUT_DIR=out)
        r = subprocess.run([sys.executable, "-P", "-s", os.path.join(HERE, "main.py")],
                           capture_output=True, text=True, env=env, timeout=30)
        assert r.returncode == 0, r.stderr
        with open(os.path.join(out, "t1.out")) as f:
            return f.read()


def encode(graphs):
    lines = [str(len(graphs))]
    for n, edges in graphs:
        lines.append(f"{n} {len(edges)}")
        lines += [f"{u} {v}" for u, v in edges]
    return "\n".join(lines) + "\n"


def test_brief_sample():
    out = run_batch("3\n5 5\n0 1\n1 2\n2 3\n3 4\n4 0\n4 6\n0 1\n0 2\n0 3\n1 2\n1 3\n2 3\n4 3\n0 1\n1 2\n2 3\n")
    assert out == "3\n3\n2\n", repr(out)


def test_edge_cases():
    graphs = [
        (1, []),
        (40, []),
        (40, [(0, i) for i in range(1, 40)]),                     # star -> 1
        (40, [(i, j) for i in range(40) for j in range(i + 1, 40)]),  # K40 -> 39
        (4, [(0, 1), (1, 0), (0, 1), (2, 3), (3, 2)]),           # dup edges -> 2
        (5, [(0, 1), (2, 3)]),                                    # isolates -> 2
    ]
    out = run_batch(encode(graphs))
    assert out == "0\n0\n1\n39\n2\n2\n", repr(out)


def test_random_vs_brute():
    rng = random.Random(20261214)
    graphs = []
    for _ in range(60):
        n = rng.randint(1, 16)
        p = rng.choice([0.05, 0.15, 0.3, 0.5, 0.8])
        edges = [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < p]
        # sprinkle duplicates / reversed
        edges += [(v, u) for u, v in edges[:3]]
        graphs.append((n, edges))
    expected = [brute(n, [(min(u, v), max(u, v)) for u, v in e]) for n, e in graphs]
    out = run_batch(encode(graphs))
    got = [int(x) for x in out.split()]
    assert got == expected, (got, expected)


def test_public_examples():
    for name in ("ex1-brief", "ex2-edges", "p1-practice"):
        with open(os.path.join(KIT, "examples", "input", name + ".in")) as f:
            text = f.read()
        with open(os.path.join(KIT, "examples", "reference", name + ".out")) as f:
            expected = f.read()
        out = run_batch(text)
        assert out.split() == expected.split(), name


if __name__ == "__main__":
    test_brief_sample()
    test_edge_cases()
    test_random_vs_brute()
    test_public_examples()
    print("all tests passed")
