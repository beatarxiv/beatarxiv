# Words that survive two errors: A_4(8, 5), 76 known, 77 wanted

## Problem

Write words of 8 letters, using only the letters 0, 1, 2 and 3. Choose as many words as you can, so that **every two of them differ in at least 5 places**.

The best known list has **76** words. Find **77**.

Such a list corrects errors. If someone reads one of your words and gets up to two letters wrong, you can still tell which word it was, because every other word on the list is further away. In coding theory the largest possible size of such a list is called A_4(8, 5): 4 letters, length 8, distance 5.

A small example is 0000, 0111, 0222, 0333, 1012, 1103, 1230, 1321, 2023, 2132, 2201, 2310, 3031, 3120, 3213, 3302. These are 16 words of length 4, and every two differ in at least 3 places. No larger list exists for that size. The first two letters must form a different pair in every word, and there are only 4 * 4 = 16 pairs.

## Easy to check, hard to beat

- There are only 4^8 = 65,536 words to choose from.
- A computer checks an answer at once.
- The gap is wide. We know 76 and the proved limit is 128.

That does not make it easy. The value 76 came from a computer search by specialists. It has stood since 2017, and nobody knows whether 77 is possible.

## What is known

- **Lower bound 76.** Antti Laaksonen and Patric R. J. Östergård, [*New Lower Bounds on Error-Correcting Ternary, Quaternary and Quinary Codes*](https://doi.org/10.1007/978-3-319-66278-7_19) (2017). They searched for codes with a large prescribed symmetry group. They found 76 words of length 9 that differ in at least 6 places. Drop one place, and you have 76 words of length 8 that differ in at least 5. The value is in A. E. Brouwer's [table of quaternary codes](https://aeb.win.tue.nl/codes/quaternary-1.html), row n = 8, column d = 5.
- **Upper bound 128.** Sort the words by their first letter and remove that letter. Each of the 4 groups is a list of words of length 7 that differ in at least 5 places. Such a list has at most 32 words, so there are at most 4 * 32 = 128. Kaloyan S. Kapralov proved both limits, A_4(7, 5) = 32 and A_4(8, 5) <= 128, in [a paper of 2000](https://www.math.bas.bg/smb/2000_PK/tom_2000/pdf/179-183.pdf) (Corollaries 3.2 and 3.3). Brouwer's table has the same 128. It comes from the [2001 table](https://doi.org/10.1023/A:1011275112159) by Bogdanova, Brouwer, Stoian N. Kapralov and Östergård.
- **A lower ceiling has been proposed.** In December 2026 Vincent M. Stark published a [computer-assisted preprint](https://github.com/vincentmstark-spec/quaternary-incompatible-layers) that gives at most 96 words. It also gives at most 82 words for length 9 and distance 6. It says that it awaits outside review. We did not check it, so this page uses 128.

## Three facts to start from

These are remarks made for this page, not results from a paper.

- **You cannot add a word to the pinned list of 76.** We tried all 65,536 words. A list of 77 has to leave out at least one of these 76.
- **In a list of 77, every place has a letter that appears at least 20 times.** Take the words with that letter there and remove the place. You get at least 20 words of length 7 that differ in at least 5 places.
- **77 words of length 9 that differ in at least 6 places would also do.** Drop any one place.

The 76-word list has a lot of symmetry. We do not know how far people have searched with less symmetry or with none.

## Witness format

```json
{"q": 4, "n": 8, "d": 5, "codewords": [[0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 1, 1, 1, 3, 3, 0]]}
```

- `codewords` lists the words. It must not be empty. Each word is a list of 8 whole numbers from 0 to 3.
- The object must have exactly the keys `q`, `n`, `d` and `codewords`.

The verifier checks that no word is listed twice and that every two words differ in at least 5 places. It uses whole numbers only and takes well under a second. It accepts at most 1000 words and files of at most 200,000 bytes. `metric_value` is the number of words.

## The pinned code

[`data/baseline_m76.json`](data/baseline_m76.json) has 76 words. Its SHA-256 is in [`data/pins.json`](data/pins.json).

The authors offer their codes [for download](https://www.cs.helsinki.fi/u/ahslaaks/codes/) without a licence, so their file is not copied here. We did study their length-9 code. Its last 4 words differ from each other in every place. Rename the letters, separately in each place, so that these become 000000000, 111111111, 222222222 and 333333333. After that, each of the other 72 words uses three letters three times each. (Before the renaming, most of them do not.) We then ran our own search for 72 such words with a symmetry group of order 9, and it found 76 words in under a minute.

**It is the authors' code in another form.** Rename the letters of their list as above and read its nine places in the order 1, 2, 3, 8, 9, 4, 6, 5, 7. The result is exactly the length-9 list that the script below makes. So the two length-9 codes are equivalent, and this folder adds only a short way to build the code. The credit for the code and for the value 76 belongs to the authors.

This script writes exactly the pinned file:

```python
import json, sys

# A word of length 9 is a 3 x 3 square, read row by row. There are nine moves (s, t):
# move the rows up by s, move the columns left by t, and turn the symbols 1 -> 2 -> 3 -> 1
# s times. Symbol 0 stays as it is.
def turn(x, s):
    return x if x == 0 else (x - 1 + s) % 3 + 1

def move(w, s, t):
    return tuple(turn(w[3 * ((r + s) % 3) + (c + t) % 3], s) for r in range(3) for c in range(3))

starts = ["002212110", "001330131", "002101221", "001113303", "003233022",
          "003022233", "132321213", "132213321", "123123312", "132132132"]
words = {(x,) * 9 for x in range(4)}                     # 4 constant words
for start in starts:                                     # 72 more words
    w = tuple(int(c) for c in start)
    words |= {move(w, s, t) for s in range(3) for t in range(3)}

# These 76 words of length 9 differ pairwise in at least 6 places. Drop the last place.
code = sorted(list(w[:8]) for w in words)
lines = ",\n".join("  " + json.dumps(w) for w in code)
open(sys.argv[1], "w").write('{"q": 4, "n": 8, "d": 5, "codewords": [\n' + lines + "\n]}\n")
```

Save it as `make76.py` and run `python3 -I make76.py out.json`.

## Commands

```bash
python3 -I -O papers/qary-code-q4-n8-d5/verify.py --self-test
python3 -I -O papers/qary-code-q4-n8-d5/verify.py papers/qary-code-q4-n8-d5/data/baseline_m76.json
python3 scripts/check_witness.py qary-code-q4-n8-d5 <candidate.json>
```

## What was checked, and what was not

- Brouwer's table was read on 2027-01-01. The page was last changed on 2026-12-04.
- We looked for a list of 77 words on the web, arXiv and GitHub on 2027-01-01 and found none. Look again before you call 77 new.
- The 2017 paper was not opened. We read the value in the authors' [2019 follow-up](https://doi.org/10.1007/s12095-018-0302-9), on the first author's page and in Brouwer's table.
- Kapralov's 2000 paper was read. Part of its proof is a computer search, which we did not rerun. The 2001 table was read only through Brouwer's page.
- An accepted list proves a lower bound. It is not peer review.

## Sources

- A. Laaksonen and P. R. J. Östergård, *New Lower Bounds on Error-Correcting Ternary, Quaternary and Quinary Codes*, LNCS 10495 (2017) 228-237, [doi:10.1007/978-3-319-66278-7_19](https://doi.org/10.1007/978-3-319-66278-7_19).
- A. Laaksonen and P. R. J. Östergård, *New lower bounds on q-ary error-correcting codes*, Cryptography and Communications 11 (2019) 881-889, [doi:10.1007/s12095-018-0302-9](https://doi.org/10.1007/s12095-018-0302-9), Table 2.
- A. E. Brouwer, [*Table of general quaternary codes*](https://aeb.win.tue.nl/codes/quaternary-1.html).
- Kaloyan S. Kapralov, [*Optimal quaternary two-error-correcting codes of length 7 have 32 codewords*](https://www.math.bas.bg/smb/2000_PK/tom_2000/pdf/179-183.pdf), Mathematics and Education in Mathematics (2000) 179-183.
- G. T. Bogdanova, A. E. Brouwer, S. N. Kapralov and P. R. J. Östergård, *Error-Correcting Codes over an Alphabet of Four Elements*, Designs, Codes and Cryptography 23 (2001) 333-342, [doi:10.1023/A:1011275112159](https://doi.org/10.1023/A:1011275112159).
- V. M. Stark, [*Incompatible layers in quaternary codes*](https://github.com/vincentmstark-spec/quaternary-incompatible-layers), preprint, December 2026.
