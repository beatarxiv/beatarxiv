# Scouting runs

## Run 1: 2026-12-10, 03:41 to about 04:30 UTC (first batch)

Searched by seven parallel workers, each with the shared brief in worker-brief.md:
- cwc: binary constant-weight codes and unrestricted binary codes (Brouwer tables, Agrell table, arXiv 2025-26).
- codes-other: q-ary covering codes (Keri tables), linear codes vs codetables.de, covering sequences, Kendall tau permutation codes, deletion, quantum, subspace codes.
- ramsey-additive: classical and hypergraph Ramsey (Radziszowski DS1 rev. 18), vdW, Schur and weak Schur, cap sets, difference triangle sets, sum-free sets.
- matmul: matrix multiplication ranks by ring, structured products (2511.10786 Table 3), polynomial multiplication ranks, additive complexity.
- evolve: AlphaEvolve, 2511.02864 (Georgiev, Gomez-Serrano, Tao, Wagner), EinsteinArena (2606.10402), Tao's optimizationproblems repo.
- designs: covering designs, covering arrays, MOLS, sorting networks, difference triangle sets, OOCs, Steiner systems.
- extremal: cages, degree-diameter, LABS sequences, no-three-in-line, Zarankiewicz, girth-5 extremal numbers, unit-distance graphs.

Added: 104 vetted, 73 leads, 61 rejected, 4 checks on board problems (242 problems after merging duplicates; raw files hold 246 records).

Merged duplicates: the three difference triangle sets from 2502.19517 were found by two workers (kept one record each, other id kept as alias). The designs worker's "other covering sequence rows" lead is covered by the codes-other covering-sequence entries.

Changed by the main session:
- poly-T6-F2 and poly-C6-F2 moved from vetted to lead: the upper bounds (14, 12) are cited to Cenk-Ozbudak 2011 / Covanov 2017 and no explicit formula was pinned.
- Schur S(6): "S(6)=538" seen elsewhere is the other indexing convention (OEIS A045652), the same result as S(6)>=537. Not a better value.

Board findings:
- A(28,10,12) >= 390 has no support found: Brouwer's d=10 code directory holds only a 365-word code (2010), Agrell's table gives 365 (upper 1977, Schrijver), and no arXiv paper states 390. The table cell itself could not be read (WebFetch cuts Andw.html at 120k characters, inside n=20 of the d=10 table).
- S(6) >= 537: nothing better found. Note S(8) >= 5372 follows from it and beats 5362 in 2607.15034 (ramsey-additive worker).
- HJ rows of 2611.22205: nothing better found. That paper also has vdW rows (e.g. W(8,3) > 522) not on the board.
- 5x5 upper*lower rank 47: nothing better found; the flip-cpd repo (MIT) holds 13 rank-47 schemes that could be pinned.
- Covering (9,1) length 90: no change (Cooper's 2004 table already lists 90).

Access limits this run (do not retry by other routes):
- Shell access to arxiv.org, aeb.win.tue.nl, GitHub API, Zenodo, fmm.univ-lille.fr is refused by the proxy; all reads went through WebFetch.
- La Jolla Covering Repository and Colbourn's covering-array tables: robots or proxy refused. LJCR froze in March 2026; successor is coveringrepository.com.
- arXiv ancillary files, House of Graphs, AlphaEvolve notebooks: not downloadable here, so most witnesses were not re-checked. Re-checked exactly by workers: LABS N=92, 98, 450, 451, 573; 28-channel depth-13 sorting network; the [50,40] covering code; DTS (5,6); cap-set and difference-basis witnesses; AlphaEvolve's 593-point kissing configuration; no-five-on-a-sphere and isosceles-free grid witnesses.

Big caveat for constant-weight codes: Brouwer's table changes almost daily (about 40 email contributors since October, several using AI). Re-read the cell on the day you attack it.

## Run 2 — 2026-12-10 (06:10–08:00 UTC, by hand, 7 workers)

Result after merge: 431 problems — 209 vetted, 4 board checks, 125 leads, 93 rejected. 160 of the vetted and board records now have the witness saved under witnesses/<problem_id>/ and re-checked exactly with a stdlib checker in tools/checkers/ (53 checkers). 20 run-1 leads became vetted and 12 were rejected; 194 problem ids are new (86 vetted).

**CORRECTION to run 1 (S(6)).** Run 1 said "S(6)=538 is only the other indexing convention". That was wrong. A 6-colouring of 1..538 with no monochromatic x+y=z (x=y allowed, the board's convention) exists: A. McKenna, github.com/mysticflounder/schur-538 commit 47c01b3, Zenodo 10.5281/zenodo.23937655, CC BY 4.0, Lean 4 proof. Replayed here with my own checker (0 violations) and with the board's papers/2610-31362-schur-s6/verify.py --require-improvement (verified, metric 538, beats 537). So S(6) >= 538; next target 539. Witness: witnesses/schur-k6/. The same repo claims S(8) >= 5382, S(11) >= 204588, S(13) >= 2045882 (not replayed).

Other board-problem findings:
- A(28,10,12) >= 390: still no source; the Brouwer cell is still unread (WebFetch truncation). Tables seen give 365.
- 5x5 upper*lower rank 47: 13 valid rank-47 schemes pinned from khoruzhii/flip-cpd commit 9eeb17f4 (10 integer); witnesses/structured-matmul-rank-structureul-n5/.
- HJ rows (2611.22205): certificates are at github.com/ysmouhib/hj-vdw-reproducibility (MIT, commit e1b4876); not yet replayed. vdW rows W(8,3) (now 534, Amaru), W(11,3), W(17,3), W(3,9) added as vetted records with witnesses checked.
- Covering (9,1) = 90: no change.

Changes to existing records worth knowing:
- Covering sequence n=12, R=2: the paper's own Appendix B codewords merge to length 159 (paper says 161). Checked twice incl. brute force over all 4096 words. Best is now 159.
- R(4,15) >= 163: the AlphaEvolve authors' repo has a valid 162-vertex graph not in paper v5 or DS1. Checked.
- R(4,20) >= 252 and R(4,21) >= 252 (Yu, arXiv 2608.18169, circulant on 251 vertices). Checked.
- R(4,18) >= 212 and R(3,18) >= 101 (Galyavin, Zenodo, CC BY 4.0). Checked.
- R(4,16) >= 178 is a personal communication only (graph checks, licence "none"); kept as a lead, published best 174.
- The C_98 orbit list printed in 2611.25143 (R(5,5;3) >= 99) is defective (two repeated orbits); the bound needs the ancillary file, which arXiv refused.
- poly-T6-F2 (rank 14) and poly-C6-F2 (rank 12): explicit F2 formulas derived and checked; back to vetted.

New areas this run: job shop / flexible job shop (Taillard 100x1000, Behnke, Dauzère; ScheduleOpt benchmarks repo as the bounds table), max-cut G-set, superpermutations (n=8, n=10 witnesses), Sidon sets in F2^t, Hadamard / conference / Golay existence targets, unit distances u(22..30), rectilinear crossing numbers K_28..K_34, Kochen–Specker in R^3, sorting-network size n=17..32, weak Schur WS(5), Zarankiewicz, girth-5 extremal numbers, degree–diameter cells, and a Dec 2026 arXiv sweep (leads only; arXiv fetches were rate-limited).

Provenance rule adopted (leads-a): a Brouwer constant-weight cell with no paper counts as vetted if the cell was read and the code file is listed in Brouwer's directory; such records say "provenance: table-only, no paper". 11 cells moved under this rule; their code files come back binary, so none are in hand.

merge.py changes: same-run duplicate ids keep the record with the better value, then status, then witness; family patterns supplied by workers are kept; ledger.md shows witness status.

Access limits this run: arXiv abs/HTML fetches rate-limited after about 25 per worker; arXiv ancillary files, Zenodo downloads and superpermutations.com (robots) refused; one GitHub clone (Chrislysen/solon) refused; Brouwer only as the fetcher's cached copy of 2026-12-09.

## Run 2b — 2026-12-10 12:00 UTC (10 minutes, famous and easy-to-picture problems)

Added raw/run2-famous.jsonl: snake-in-the-box n=9..13 (vetted, witnesses from github.com/Math-AI-Caltech/Snake-in-the-Box commit 46c7653 checked with tools/checkers/snake_check.py; n=9 191 and n=10 379 match the live table at minortriad.com/snake, n=11..13 there are 750/1480/2946, newer than the paper's and not in hand), coil-in-the-box n=9 (192), R(5,5) (43..46, Angeltveit-McKay 2409.15709v2; lower-side witness not pinned yet), smallest 5-chromatic unit-distance graph (449, Heule-Przybocki 2611.28518; lead, needs a SAT certificate). World TSP was already a lead (Nagata 7,515,755,912 vs lower bound 7,512,218,268, gap 0.047%, read today on math.uwaterloo.ca/tsp/world).
Also seen: origin/scout/claude-ledger exists (commit 77df1c5, pushed from another session), and main has A(28,10,12) >= 392 merged (#15), so the "no source for 390" note is superseded by a board result.

## Run 3 — 2026-12-17 21:25–21:37 UTC (twelve minutes, four workers, fresh areas)

Added raw/run3-numbers.jsonl, raw/run3-instances.jsonl, raw/run3-codes-circuits.jsonl, raw/run3-picture.jsonl (each with a -notes.md). Ledger 439 -> 504 problems: 65 added (13 vetted, 48 leads, 4 rejected), 20 of them with a witness saved and replayed. No existing record changed status.

- numbers (12 vetted, 4 leads, 3 rejected): sets with distinct subset sums, OEIS A276661, n = 11..20 (n=12: max 1157, Ven Popov, Nov 2025, against Conway-Guy 1164 and proved >= 924; n = 14..20 by Zachary Sharp, Oct 2026); primes in arithmetic progression (longest known 27, no AP-28 listed; smallest known AP-27 ends at 696112717486210091, Rob Gahan / PrimeGrid 2019, not proved minimal while k = 24..26 are). Leads: Cunningham chains (lengths 17 and 19; values from Wikipedia, probable-prime check only above 3.3e24), sum of three cubes for k = 114 (existence only), Ta(7) upper bound. Rejected as already in the ledger: Golomb 29 marks, Costas 32/33.
- picture (1 vetted, 8 leads): smallest 4-chromatic graph of girth 6, between 29 and 64 vertices (Rampone, arXiv 2608.23652; graph from github.com/glaucorampone/G64 commit 355483c, MIT, replayed: girth 6, no 3-colouring). Leads: Kobon triangles with 16 lines (72 known, upper bound 74; OEIS A006066 read through fetch summaries only, no coordinates in hand), peaceable queens n = 24 (84, placement replayed; first open case per the page is n = 22), uncrossed knight's path n = 15, Mrs Perkins's quilt, triangle-free 6-chromatic (32..40) and two more girth/chromatic pairs, arXiv 2612.10125.
- codes-circuits (0 vetted after review, 7 leads): AES MixColumns in 88 XOR gates, AES inverse MixColumns in 88, AES S-box in 103 gates and in 28 AND gates (all four circuits from github.com/usnistgov/Circuits commit 12030e3, replayed with tools/checkers/ncff_circuit_check.py); q-analogue of the Fano plane 333 <= A_2(7,4;3) <= 381 (no witness located); single-deletion codes n = 12..14 (316 vs 320 at n = 12, arXiv 2504.00613); permutation arrays (no maintained table found).
- instances (0 vetted, 29 leads, 2 rejected): Mona Lisa 100K TSP (tour 5,757,191, Nagata 2009; bound 5,757,084; gap 107), five more art TSPs, Sloane's independent-set graphs (1dc.2048: 172 vs 174), DIMACS colouring and clique instances (C2000.9 clique 80), QAPLIB (tai256c, wil100 about 1.5 % from the bound). Rejected: QAPLIB tho40, wil50, tai50b, tai60b (arXiv 2612.09816 abstract says proved optimal) and five DIMACS clique instances marked optimal. Nothing downloaded, so no witness or instance file is in hand for any of these.

Main-session review (tools/merge.py, block "Run 3 review"):
- aes-mixcolumns-xor-count demoted vetted -> lead: the 88-XOR circuit replays, but only ePrint abstract pages were read (PDF refused) and the NIST repo does not say whose circuit the file is. Value is sound; attribution is not confirmed.
- sum-distinct-n14-20 (a placeholder written three times) dropped in favour of the per-n records.
- Notes added to gcol-dsjc1000-5 and gcol-dsjc500-5: the worker's values (83, 48) come from 2011-2012 sources; 82 and 47 are remembered from later papers but were not checked today.
- Replayed here: sum-distinct-n12, prime-ap-min-end-k27, aes-mixcolumns-xor-count, min-chromatic-girth-k4-g6 with the workers' checkers; n=12 set and the AP-27 also re-checked with separate code (brute-force subset sums; Miller-Rabin with the first twelve prime bases, deterministic below 3.3e24).

New checkers: prime_ap_check.py, cunningham_check.py, sum_distinct_check.py, ncff_circuit_check.py, chromatic_girth_check.py, peaceable_queens_check.py.

Access limits this run: eprint.iacr.org PDFs refused (robots); shell downloads from www.math.uwaterloo.ca, oeis.org and coral.ise.lehigh.edu refused by the proxy, www.info.univ-angers.fr did not resolve; subspacecodes.uni-bayreuth.de returned only its n = 8 content; pzktupel.de old Andersen URLs came back empty; several pages were stored copies a few days old (pzktupel records page 2026-12-11, Waterloo Mona Lisa page 2026-12-14). Many facts in the picture file came through fetch summaries rather than raw pages.

Not started (time): CVRPLIB X, SteinLib, Walshaw partitioning archive, DNA / ternary / Z-channel codes, multicolour Ramsey, Earth-Moon, existence targets (99-graph, 2-(22,8,4), plane of order 12), social golfer, queens domination, postage stamp, sparse rulers, Golomb 30+, and the full December arXiv sweep.

## Run 4 — 2026-12-17 21:39–21:44 UTC (five minutes, four workers, second pass on the same day)

Added raw/run4-kobon.jsonl, raw/run4-existence.jsonl, raw/run4-instances.jsonl, raw/run4-codes.jsonl (written as run3-b-*, renamed so they merge after run 3). Ledger 504 -> 524: 20 added (0 vetted after review, 16 leads, 4 rejected), 6 records updated. Day total: 439 -> 524, 85 added (13 vetted, 64 leads, 8 rejected), 22 with a replayed witness.

- kobon: new checker tools/checkers/kobon_check.py (simple arrangements only; self-test passes). Arrangements from github.com/ud1/kobon-solutions (the gallery OEIS links; no top-level licence file) replay for 15 lines (65) and 17 lines (85); both are optimal, so those two are recorded as rejected (no gap). kobon-n16 stays a lead: OEIS A006066 row "16 >= 72 74 [Bader]", Bader's page gives 72 with upper bound 74 and pictures only; the saved 16-line arrangement has a triple point and the checker rejects it, so it is not counted as in hand. All web text came through fetch summaries.
- existence: leads for R(3,3,3,3) (survey rev. 18 of 2026-04-24 lists 51..62, read only as quoted in arXiv 2610.36648, which claims an upper bound of 60; no K_50 colouring located), Conway's 99-graph (open per arXiv 2608.11211 v3), Moore graph of degree 57 (open per arXiv 2606.29183; arXiv 2010.13443 claims non-existence), projective plane of order 12, a Steiner system with t = 6, and a placeholder for other multicolour Ramsey cells. Rejected: 2-(22,8,4) design (shown not to exist, 2006) and R(3,3,4) = 30 (exact).
- instances: DIMACS colouring values corrected from Moalic and Gondran, arXiv 1401.2184 Table 1: DSJC1000.5 83 -> 82, DSJC500.5 48 -> 47; DSJC1000.9 (222), flat1000_76_0 (81), C2000.5 (145), C4000.5 (259) confirmed there. No lower bounds found; nothing after 2019 checked. New leads: Walshaw `auto` 2 parts 0 % imbalance (cut 10101), CVRPLIB X-n1001-k43 (72,332; re-check, no finder or bound shown).
- codes: Brouwer's ternary and quaternary tables: A_3(7,3) 99..111, A_3(8,3) 252..333, A_4(6,3) 164..176, A_4(7,4) 128..155, A_4(9,6) 76..120, plus leads A_3(9,4), A_4(8,5) and a Z-channel n = 11 placeholder.

Main-session review: the five ternary/quaternary cells were written as vetted and are demoted to lead (table-only, read through fetch summaries, no code in hand, lower bounds without an opened source). kobon-n16 witness_in_hand set to false (not replayed). The from-memory notes on DSJC1000.5 and DSJC500.5 are replaced by what was read.

Access limits: subspacecodes.uni-bayreuth.de again returned only n = 8; shell fetch of aeb.win.tue.nl and cs.rit.edu refused; SteinLib set page failed; Radziszowski's survey text was cut before Section 6.

## Run 5 — 2026-12-20 19:14–20:10 UTC

Asked for: Alex wrote "proceed" on Dec 20; the main chat read that as carrying the scouting on (finish the leads closest to a benchmark, then new well-known problems, push, report). At 19:48 UTC the main chat asked every thread to stop at a clean point because the week's credit was going fast, so there was one pass only and no second wave.

Board first: main moved from 48 to 90 benchmarks (commit 0fbba3f, PRs up to #150). A snapshot is in board-snapshot.json. Shell network on this day: GitHub hosts only. OEIS entries were read raw from the OEIS's own data repository on GitHub (raw.githubusercontent.com/oeis/oeisdata), which fixes the Dec 17 problem of reading OEIS through summaries. arXiv, tables and other pages came through WebFetch (summaries, or verbatim on request); each record says how each number was read.

Eight workers, one area each (brief: worker-brief-run5.md, which adds a fifth bar for vetted: witness saved and replayed, and a named holder):
- kobon: Kobon triangles, every open n up to 34. New checker kobon_check2.py handles lines through a common point and parallel lines. 10 vetted (n = 16, 18, ..., 34), 5 leads (n = 39, 40, 44, 47, 48 are where movement is likely), 2 no-gap (15, 17). The 72-triangle arrangement for 16 lines replays (it is a simple arrangement with integer coefficients). Caveat: every vetted value equals the maximum conjectured by Parpalak and Utkin (2026), so a beat would refute their conjecture.
- circuits: 8 vetted (AES MixColumns 88 XOR, holder J. Jean per the ePrint 2026/1481 abstract page; depth-3 MixColumns 97; InvMixColumns 88; AES S-box 103 gates; Whirlpool 376; Grostl MixBytes 339; AES-field multiplier 107 gates; 16-bit binary polynomial multiplier 349 gates), 2 leads. Board: aes-sbox-mc agrees with the literature.
- geometry: 9 vetted (kissing configurations in dimensions 12, 18, 19, 20, 21 replayed with exact integer checks; no-three-in-line on the 75 by 75 grid, 148 of at most 150; Heilbronn in the unit square for 15 and 16 points), 8 leads, 2 rejected.
- recreational: 28 vetted (peaceable queens n = 22..30; stepping stones n = 7..12; topswops n = 23, 29, 31, 37, 41; Mondrian art n = 67; no axis-parallel square n = 17; Mrs Perkins's quilt; 3-AP-free subsets of 1..212; Taxicab(7); superpermutation n = 7 at 5905), 6 leads, 4 rejected.
- codes: 9 vetted (A4(9,6) = 76, A4(8,5) = 76, A3(9,4) = 243 rebuilt from published generators; subspace code A2(7,4;3) = 333; A(23,8,6) = 77, A(27,8,6) = 130; single-deletion codes n = 12, 13, 14), 26 leads (four q-ary cells with no code obtainable; 18 permutation-array cells read from garbled table text), 2 rejected. Board: no published value equals or beats the 13 code benchmarks; the old ledger doubt about A(28,10,12) = 390 is resolved (sourced to Brouwer's file).
- arxiv-dec: sweep of 2026-11-25..12-20. 17 vetted (nine binary linear codes of dimension 19 from arXiv 2612.07669 with generator matrices replayed; rectilinear crossing numbers with point sets replayed; a degree-diameter cell), 21 leads, 10 rejected. arXiv live fetches were rate-limited all session; only stored copies were read, and announcement days Dec 15–17 were covered by search hits only.
- older-leads: 57 of the 126 Dec 10 leads handled: 35 vetted (job-shop instances, twelve degree-diameter cells, no-five-cospherical grids, isosceles-free grids, maximal determinants, Zarankiewicz z(16,18;3,3), superpermutation n = 9, regular induced subgraphs, girth-5 extremal number n = 74) plus new book Ramsey B4-B7 and W(16,3) > 4137; 3 rejected; ledger records for board problems refreshed with the board's values (Schur S(6) 545, W(8,3) 568, W(11,3) 1299, W(17,3) 4278, Sidon 288).
- board-audit: 73 of the 90 board benchmarks compared with the literature. Written to board-audit.md (not merged into the ledger; raw file raw/run5-board-audit.jsonl).

Ledger: 524 -> 651 problems. Vetted 229 -> 326 (103 newly vetted: 55 new problems and 48 leads finished; see run5-new-vetted.md), leads 190 -> 192, rejected 101 -> 119, checks on board problems 4 -> 14. 278 vetted records have a witness in hand. No Dec 17 record disappeared.

Main-session review (tools/merge.py, block "Run 5 review"):
- kissing-d11 demoted to lead: best known 604 has no configuration in hand (only 593 replays). superperm-n10 demoted to lead: the 4,034,853 word is not in hand.
- poly-T6-F2 and poly-C6-F2 stay leads: formulas now replay, but the papers credited for the values were not reachable, so the holders are second-hand.
- aes-mixcolumns-xor-count lifted to vetted with a note: the ePrint PDF was still not opened; the credit rests on the abstract page and a second author's credit.
- kobon-n16 and qary-A4-9-6: Dec 17 demotions removed, both now replay.
- New field `on_board` on 24 ledger records whose problem_id equals a board id (board best, baseline, status on 2026-12-20). This is exact-id matching only; families named differently on the two sides (covering sequences, matrix multiplication ranks, Golomb rulers, Hales-Jewett) are not matched yet.
- Replayed by the main session with the workers' checkers: Kobon 16 lines (72), kissing d12 (841), stepping stones n = 10 (100), topswops n = 41 (1694), 3-AP-free n = 212 (43), R(6,8) >= 137 graph. Re-checked with separate code: stepping stones n = 10, topswops n = 41, superpermutation n = 7 (5905, all 5040 permutations), 3-AP-free n = 212, no-three-in-line n = 75 (148 points, no collinear triple). All agree.

Board findings (details and sources in board-audit.md; none of this was posted or changed on the board):
- ramsey-s6-t8: board best 135. Public certificates give R(6,8) >= 136 (W. Mitchell, 2026-12-17) and >= 137 (C. Hamilton, 2026-12-18), in the leaps-in-bounds registry; the 137 graph replays here.
- Five beats on the board were already matched or exceeded by public values when made (van-der-waerden-r11-k3 1210 and 1220, van-der-waerden-r17-k3 3683..3732, hales-jewett-t6-r3 6692, hales-jewett-t8-r3 118298, binary-cyclic-covering-sequence-n9-r1 71); the board's current best values there are still right.
- Opposite bounds out of date on nine benchmarks (weak-schur-k5 1630 -> 649; snake-in-the-box n9 255 -> 240, n10 511 -> 495; cage-k4-g10 243 -> 245; affine-cap-set-n9 3024 -> 2070; covering sequences n11 31 -> 38, n12 52 -> 62; hypercube-c4-free-n8 none -> 694; sorting-network-size-n13 43 -> 44 claimed).
- To confirm with a raw read: labs-energy-n107 baseline 645 (two workers read 673 in copies of the cited paper); hypercube-c4-free-n8 (arXiv 2611.27284 is said to prove 682 exact); sorting-network-size-n13 (unrefereed preprints claim S(13) = 45, which would close it).

Access limits: hosts refused to the shell by this session's network settings (everything except GitHub), so the instance leads (TSP art instances at Waterloo, Sloane's independent-set graphs, DIMACS, QAPLIB, CVRPLIB, Walshaw) were not touched: their files are not on GitHub from an official source. Refused or unreadable through fetch: IACR ePrint PDFs, two ToSC pages, La Jolla Covering Repository, the live subspace-code table, Zenodo files, Chernov's knight-path pages, OEIS b-files stored in Git LFS. Not retried by other routes.

Left undone (stopped for cost, nothing else started): a second pass on the 192 leads (Kobon n = 39..48, the 604-point kissing configuration in dimension 11 and Cohn's coordinate file for dimensions 9..17, superpermutation n = 10, four q-ary cells, 18 permutation-array cells, 24 R(3,k) leads that need hours of checking each); five December arXiv papers found but not read (2612.27521, 2612.27463, 2612.29241, 2612.20554, 2612.29020); matching the remaining board families to ledger ids; raw re-reads of facts that came through fetch summaries.
