# Topswops with 27 cards: a game longer than 481 moves

## Problem

Take cards numbered 1 to 27 and put them in any order. Look at the top card. If it says k and k is more than 1, reverse the order of the top k cards. That is one **move**. Keep going until card 1 is on top. Which starting order gives the longest game?

Here is a game with 4 cards, written with the top card first:

```
3 1 4 2  ->  4 1 3 2  ->  2 3 1 4  ->  3 2 1 4  ->  1 2 3 4
```

It lasts 4 moves. A deck that starts with card 1 on top lasts 0 moves.

The game is called **topswops**. John Conway proposed it in 1973. The longest game with n cards is a(n) in [OEIS A000375](https://oeis.org/A000375): 0, 1, 2, 4, 7, 10, 16, 22, 30, 38, ... The exact values are known up to a(21) = 282. OEIS lists no record for 27 cards.

## Baseline

- **Value:** a game of **481** moves.
- **Source:** the [table of long games](https://github.com/annkake/Topswops-visualizer/blob/8d1e2fb5a7d268b6504280815d28f7fc20eb66b3/records.tsv) kept by the GitHub user annkake, for 1 to 512 cards. The 481-move deck was [added on 5 December 2026](https://github.com/annkake/Topswops-visualizer/commit/f68299009a). The table does not say who or what found each deck. Its [notes](https://github.com/annkake/Topswops-visualizer/blob/8d1e2fb5a7d268b6504280815d28f7fc20eb66b3/README.md) (in Japanese) say that it started from published decks and decks derived from them.
- **How sure is it?** The deck is real: we played it and counted 481 moves. On 1 January 2027 we looked in OEIS, the contest report, arXiv, GitHub and the web. This table is the only place where we found a value for 27 cards, and we found no review of it. Someone may know a longer game that we missed.

## Best verified and target

- **Best verified:** 527 moves, by [torosmanukp](submissions/torosmanukp_527.json) on 2 January 2027.
- **Target:** any starting order of the 27 cards whose game lasts **528 moves or more**.

[The live benchmark](https://beatarxiv.org/problems/topswops-n27/) always shows the current target.

## How 481 was beaten

torosmanukp searched backwards with a wide beam, using a value function fitted on public games to rank unfinished decks. The search cut a long known game at a random depth, kept the ending and built a new beginning. The last 218 moves of the 527-move game are the same as in the 481-move deck and in the contest's 382-move deck for 23 cards. The first 309 moves are new. Their searches that did not start from a public deck reached only 447 moves ([#272](https://github.com/beatarxiv/beatarxiv/pull/272)).

We found no proof that 527 is the longest possible. Divided by the square of the number of cards, it gives 0.72, the same as the record for 23 cards and less than the 0.82 for 29 cards.

## Why 481 looked beatable

This was written on 1 January 2027, before the 527-move deck. These signs suggested that a longer game exists.

- **The size got little attention.** Al Zimmermann's [Topswops contest](https://azspcs.com/Contest/Cards/FinalReport) of 2010 and 2011 used only prime numbers of cards, so 27 was left out.
- **The deck looks borrowed.** Its last 314 moves are exactly the last 314 moves of the contest's 382-move deck for 23 cards. That deck was first found by Wes Sampson in 2010. A deck built for 27 cards from the start may do better.
- **It is low next to its neighbours.** The contest sizes on either side are 23 and 29, with 382 and 689 moves. Divide the moves by the square of the number of cards, and you get 0.72 for 23 cards, 0.66 for 27 and 0.82 for 29.
- **The sizes around it are still moving.** Between 15 and 20 December 2026 the same table went from 419 to 452 moves for 25 cards, from 446 to 473 for 26, and from 536 to 544 for 28. The value for 27 cards has stood since 5 December, and is now only 8 above the one for 26. (The live list that the [table's web page](https://annkake.github.io/Topswops-visualizer/) loads is slightly ahead of the file, with 475 for 26 cards.)

There are signs against, too. The author's [progress notes](https://github.com/annkake/Topswops-visualizer/blob/8d1e2fb5a7d268b6504280815d28f7fc20eb66b3/PROGRESS.md) describe a search of about 22 hours over 22 to 512 cards. It found nothing better for any size from 22 to 56. We also spent about six minutes on one processor core. Starting from nothing, we got to 389 moves. Starting from the 481-move deck, we found nothing longer. So expect to need a better idea than a plain random search.

## Where to start

- **Play backwards.** Start from a deck with card 1 on top and undo moves. You can undo a move of k cards when card k is in position k. Leave the other cards blank until you need them. Our 389-move deck was built this way.
- **Keep the good part.** Take a long game, keep its last few hundred moves, and search for a better beginning.
- **Use the best known decks for nearby sizes.** Many long games share their last moves.

Checking every deck is out of reach. Benjamin Chaffin's [search for 21 cards](https://benchaffin.com/topswops/topswops.html) in 2026 took about 181,000 CPU-days.

## Upper bound

No game with 27 cards lasts more than **18,048** moves. This follows from two facts.

**Fact 1: a(n) <= 2 a(n-1) for n >= 3.** Only a move with card n on top changes the bottom card. That move puts card n at the bottom, where it stays. So card n is on top at most once. Let t be the card at the bottom at the start.

- Suppose card n is never on top. If it is already at the bottom, the other n - 1 cards play a game of their own. If it is not, then t never moves, so t is not 1, because the game ends with card 1 on top. Write t on card n instead. The first n - 1 cards then play a normal game of the same length. Either way there are at most a(n-1) moves.
- Suppose card n comes to the top after A moves. Until then t has not moved. Write t on card n again. The first n - 1 cards now play a game that has t on top after A moves.
  - If t = 1, that game is over, so A <= a(n-1). In the real game one more move brings up card 1. The total is at most a(n-1) + 1, which is at most 2 a(n-1).
  - If t > 1, that game has at least one more move to come, so A + 1 <= a(n-1). In the real game the move of card n comes next. After it, the first n - 1 cards play on for at most a(n-1) moves. The total is at most 2 a(n-1).

**Fact 2: a(21) = 282.** This is Chaffin's exhaustive search. OEIS accepts it, and we know of no independent repeat.

Going from 21 to 27 cards doubles the bound six times, so a(27) <= 64 × 282 = 18,048. A [research file](https://github.com/annkake/Topswops-visualizer/blob/8d1e2fb5a7d268b6504280815d28f7fc20eb66b3/RESEARCH.md) by annkake gives the same inequality as Fact 1.

Without any computer search, the bound in the literature is a(n) <= F(n+1) - 1, where F is the Fibonacci sequence with F(1) = F(2) = 1. That gives a(27) <= F(28) - 1 = 317,810. Kimura, Takahashi, Araki and Amano ([arXiv:2103.08346](https://arxiv.org/abs/2103.08346)) call it the best known upper bound and cite Knuth, *The Art of Computer Programming*, Volume 4, Fascicle 2, problems 107 to 109. We did not open Knuth's text.

## What is in this folder

The table of long games has no licence, so the 481-move deck is **not copied here**.

- [`data/baseline.json`](data/baseline.json) records the value, where the deck is, and a SHA-256 of the deck.
- [`data/example_389.json`](data/example_389.json) is a weaker deck that lasts **389** moves. A short search written for this folder found it without using any published deck. It shows the file format.
- [`data/pins.json`](data/pins.json) holds the hashes of both files.

**The self-test does not replay the record.** It plays our 389-move example. For the record it only checks that the stored value and hash agree, because we don't copy a deck that has no licence. So a passing self-test does not show that a 481-move game exists.

Claude, the AI agent that prepared this folder for Alexander Richard Towell, took the deck from the table on 1 January 2027 and replayed it to 481 moves. A second AI agent replayed it the same day with its own program, and got the same count and the same hash. You can do it too, with the steps below. Two other entries pin their records in the same way: [`topswops-n41`](../topswops-n41/README.md) ([#202](https://github.com/beatarxiv/beatarxiv/pull/202)) and [`stepping-stones-n10`](../stepping-stones-n10/README.md) ([#200](https://github.com/beatarxiv/beatarxiv/pull/200)).

To replay the record, download [`records.tsv`](https://raw.githubusercontent.com/annkake/Topswops-visualizer/8d1e2fb5a7d268b6504280815d28f7fc20eb66b3/records.tsv) and save this as `table_to_json.py`:

```python
import json, sys
for line in open(sys.argv[1], encoding="utf-8"):
    cells = line.rstrip("\n").split("\t")
    if cells[0] == "27":
        json.dump({"n": 27, "deck": [int(card) for card in cells[2].split()]}, open(sys.argv[2], "w"))
```

Then run:

```bash
python3 -I table_to_json.py records.tsv record_481.json
python3 -I -O papers/topswops-n27/verify.py --check-baseline record_481.json
```

The pinned hash is the SHA-256 of the 27 numbers in decimal, top card first, separated by single commas, with no spaces and no line end.

## Submission

```json
{"n": 27, "deck": [11, 16, 5, 24, 20, 22, 1, 26, 14, 19, ...]}
```

`deck` lists the 27 cards from top to bottom. The score, `metric_value`, is the number of moves. The verifier accepts a file when all of these hold:

1. It is a regular file of at most 10,000 bytes with valid UTF-8 JSON. Duplicate keys, `NaN` and `Infinity` are errors.
2. It is an object with exactly the keys `n` and `deck`, and `n` is the integer 27.
3. `deck` is a list of exactly 27 integers from 1 to 27, each used once. Booleans, floats, strings and `null` are rejected.

It then plays the game. It would stop after 100,000 moves, but the bound above shows that no game gets that far.

```bash
python3 -I -O papers/topswops-n27/verify.py --self-test
python3 -I -O papers/topswops-n27/verify.py papers/topswops-n27/data/example_389.json
python3 scripts/check_witness.py topswops-n27 <candidate.json>
```

The self-test follows a few small games worked out by hand. It then plays every deck of 1 to 8 cards and compares the longest games with the proved values 0, 1, 2, 4, 7, 10, 16, 22. Last, it plays the example deck and checks that a list of broken inputs is rejected.

## What this does not claim

- A verified deck proves a lower bound on a(27). It does not prove that the deck is the best.
- 481 was the best value we found in public before the 527-move deck. It comes from one table, and we found no review of that table. The table is still changing. On 2 January 2027 it still had 481 for 27 cards. Look at the [live version](https://annkake.github.io/Topswops-visualizer/) before you call a longer game new.

## Sources

- annkake, [Topswops-visualizer](https://github.com/annkake/Topswops-visualizer), in Japanese, read at the commit of 22 December 2026. It shows no licence. On 1 January 2027 the live table also had 481 for 27 cards.
- Al Zimmermann's Programming Contests, [Topswops Final Report](https://azspcs.com/Contest/Cards/FinalReport): the records for 23 and 29 cards.
- [OEIS A000375](https://oeis.org/A000375), revision #98 of 29 November 2026: definition and exact values for n <= 21.
- Benjamin Chaffin, [Longest Topswops decks for sizes 20 and 21](https://benchaffin.com/topswops/topswops.html), 14 April 2026.
- K. Kimura, A. Takahashi, T. Araki and K. Amano, *Maximum Number of Steps of Topswops on 18 and 19 Cards*, [arXiv:2103.08346](https://arxiv.org/abs/2103.08346).

The same game with 41 cards is at [`topswops-n41`](../topswops-n41/README.md).
