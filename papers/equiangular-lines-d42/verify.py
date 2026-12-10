"""Exact verifier: real equiangular lines in dimension 42."""
import argparse
import json
import sys
from pathlib import Path

MAX_BYTES = 262_144
BASELINE = 276
MAXIMIZE = True

DIM = 42
MAX_LINES = 300
MAX_COSINE_PART = 1024


def certify_psd_rank(a):
    """Symmetric fraction-free Schur elimination, pivoting on a positive diagonal."""
    n = len(a)
    previous = 1
    for k in range(n):
        diagonal = [a[i][i] for i in range(k,n)]
        if min(diagonal) < 0:
            raise ValueError("Gram matrix is not positive semidefinite")
        p = next((i for i in range(k,n) if a[i][i] > 0), None)
        if p is None:
            # A PSD matrix with zero diagonal has zero off-diagonal as well.
            if any(a[j][i] != 0 for j in range(k,n) for i in range(k,j)):
                raise ValueError("zero diagonal with nonzero off-diagonal")
            return k
        if k == DIM:
            raise ValueError("Gram rank exceeds 42")
        if p != k:
            a[p],a[k] = a[k],a[p]
            for row in a:
                row[p],row[k] = row[k],row[p]
        pivot = a[k][k]
        for j in range(k+1,n):
            row = a[j]
            for i in range(k+1,j+1):
                value, remainder = divmod(pivot*row[i]-row[k]*a[i][k], previous)
                if remainder:
                    raise ValueError("fraction-free elimination invariant failed")
                row[i] = a[i][j] = value
        previous = pivot
    return n


def score(doc):
    n,c,s = doc.get("n"),doc.get("cosine"),doc.get("signs")
    if set(doc) != {"n","cosine","signs"} or type(n) is not int or not 2 <= n <= MAX_LINES:
        raise ValueError("invalid number of lines")
    if type(c) is not list or len(c) != 2 or any(type(v) is not int for v in c):
        raise ValueError("cosine must be two exact integers")
    p,q = c
    if not 0 < p < q <= MAX_COSINE_PART:
        raise ValueError("cosine must be strictly between zero and one within the integer cap")
    if type(s) is not str or len(s) != n*(n-1)//2 or set(s)-{"+","-"}:
        raise ValueError("incorrect packed pair signs")
    a = [[0]*n for _ in range(n)]
    for j in range(n):
        a[j][j] = q
        for i in range(j):
            a[i][j] = a[j][i] = p if s[j*(j-1)//2+i]=="+" else -p
    certify_psd_rank(a)
    return n


def controls(doc):
    return [{"n":7,"cosine":[1,5],"signs":"-"*21},
            {"n":43,"cosine":[1,5],"signs":"+"*903},
            {"n":2,"cosine":[True,5],"signs":"+"},
            {"n":2,"cosine":[1,5],"signs":"0"}]


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def reject_constant(_):
    raise ValueError("non-finite JSON constant")


def read_witness(path):
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("expected a regular JSON file within the byte cap")
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("file exceeds byte cap")
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                     parse_constant=reject_constant)
    if not isinstance(obj, dict):
        raise ValueError("expected a JSON object")
    return obj


def beats_baseline(value):
    return value > BASELINE if MAXIMIZE else value < BASELINE


def self_test():
    fixture = Path(__file__).resolve().parent / "data" / "baseline.json"
    witness = read_witness(fixture)
    value = score(witness)
    if value != BASELINE or beats_baseline(value):
        raise ValueError("baseline scored incorrectly")
    for candidate in controls(witness):
        try:
            score(candidate)
        except ValueError:
            continue
        raise ValueError("negative control accepted")
    print(f"OK: baseline {value}; negative controls rejected.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--require-improvement", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            return self_test()
        if args.candidate is None:
            parser.error("supply a candidate JSON file or --self-test")
        value = score(read_witness(args.candidate))
        if args.require_improvement and not beats_baseline(value):
            raise ValueError(f"valid witness ({value}) does not improve the pinned baseline")
        print(json.dumps({"verified": True, "metric_value": value}))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
