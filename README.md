[![Actions Status](https://github.com/timvink/sudoku-solver-ocr/actions/workflows/unit_test.yml/badge.svg)](https://github.com/timvink/sudoku-solver-ocr/actions)

# Next Move: a sudoku solver that reads photos

Stuck on a sudoku? Show it to the camera. The app reads the puzzle from the photo and shows the easiest next move, with the reason for it.

![The app showing the next move for a sudoku it read from a photo](.github/screenshot.png)

This repository builds on [timvink/sudoku-solver](https://github.com/timvink/sudoku-solver), a sudoku solver that explains which technique you need. This updated version was built by Claude Fable 5.2 (Anthropic). It adds the web app, 11 more solving techniques, including the two from [sudoku-solver#2](https://github.com/timvink/sudoku-solver/issues/2), and a list of [bug fixes](#changes-since-sudoku-solver).

## Run the app

You need [uv](https://docs.astral.sh/uv/) and the [Codex CLI](https://developers.openai.com/codex/cli/), signed in.

```bash
make serve
```

Open http://127.0.0.1:8000. Take a photo with your webcam, upload one, drop or paste one, or try an example photo.

- **Next move** makes the move and shows the one after it. The arrow keys work too, and `P` plays all moves.
- **Notes** shows the candidates of every empty cell.
- Tap a cell to correct a digit that was read wrong.
- A digit you filled in that does not fit the printed puzzle is marked, so you can remove it.

### How a photo becomes a move

1. The browser shrinks the photo and sends it to the local server.
2. The server asks Codex to read the grid, with the prompt in [`webapp/prompt.md`](webapp/prompt.md) and the answer format in [`webapp/schema.json`](webapp/schema.json). Codex tells printed digits from digits you filled in.
3. The solver checks the grid and returns every move to the solution, easiest first.

The server only listens on your own machine. Reading a photo sends it to OpenAI through your Codex login. Codex runs without your own configuration, so without your MCP servers, in a read-only sandbox and in a folder that holds only the photo.

Set `SUDOKU_CODEX_MODEL` or `SUDOKU_CODEX_EFFORT` (default `low`) to read photos with another model or reasoning effort, and `PORT` for another port.

## Use the solver in Python

```python
from sudoku_solver_tim import Puzzle

puzzle = Puzzle.from_string(
    "..1957.63...8.6.7.76913.8.5..726135.312495786.56378...1.86.95.7.9.71.6.8674583..."
)

# The easiest next move, without making it
step = puzzle.next_step()
print(step)
# > Candidate Lines: In box 9, 4 must be in column 8, so it cannot be elsewhere in that column.
step.eliminations  # (row, column, digit), counted from 0
# > ((2, 7, 4), (5, 7, 4))

# Make the easiest next move
puzzle.solve_step()

# Or solve the puzzle
puzzle.solve()
puzzle.strategies_used
# > {'Candidate Lines', 'Single Candidate'}

print(puzzle)
# > ┏━━━━━━━┯━━━━━━━┯━━━━━━━┓
# > ┃ 2 8 1 │ 9 5 7 │ 4 6 3 ┃
# > ┃ 4 3 5 │ 8 2 6 │ 9 7 1 ┃
# > ┃ 7 6 9 │ 1 3 4 │ 8 2 5 ┃
# > ┠───────┼───────┼───────┨
# > ┃ 8 4 7 │ 2 6 1 │ 3 5 9 ┃
# > ┃ 3 1 2 │ 4 9 5 │ 7 8 6 ┃
# > ┃ 9 5 6 │ 3 7 8 │ 2 1 4 ┃
# > ┠───────┼───────┼───────┨
# > ┃ 1 2 8 │ 6 4 9 │ 5 3 7 ┃
# > ┃ 5 9 3 │ 7 1 2 │ 6 4 8 ┃
# > ┃ 6 7 4 │ 5 8 3 │ 1 9 2 ┃
# > ┗━━━━━━━┷━━━━━━━┷━━━━━━━┛
```

A puzzle can also be made from 9 rows of 9 digits, with 0 for an empty cell: `Puzzle(grid)`.

`puzzle.steps()` gives one move after another until the puzzle is solved. Each `Step` names the technique, the digits to place, the candidates to remove, the cells and houses of the pattern, and the reason in one sentence.

To solve with some techniques only:

```python
from sudoku_solver_tim.strategies import single_candidates, single_position

puzzle.solve(strategies=[single_candidates, single_position])
```

## Techniques

The solver always makes the easiest move it can find, in this order:

| Level | Techniques |
| --- | --- |
| Easy | [Single Candidate](https://www.sudokuoftheday.com/techniques/single-candidate), [Single Position](https://www.sudokuoftheday.com/techniques/single-position) |
| Medium | [Candidate Lines](https://www.sudokuoftheday.com/techniques/candidate-lines), [Double Pairs](https://www.sudokuoftheday.com/techniques/double-pairs), [Multiple Lines](https://www.sudokuoftheday.com/techniques/multiple-lines) |
| Advanced | [Naked](https://www.sudokuoftheday.com/techniques/naked-pairs-triples) and [Hidden](https://www.sudokuoftheday.com/techniques/hidden-pairs-triples) Pairs, Triples and Quads |
| Master | [X-Wings](https://www.sudokuoftheday.com/techniques/x-wings), Unique Rectangle, BUG+1, Skyscraper, Two-String Kite, XY-Wing, [Swordfish](https://www.sudokuoftheday.com/techniques/swordfish), XYZ-Wing, W-Wing, Simple Colouring, Jellyfish, XY-Chain, [Forcing Chains](https://www.sudokuoftheday.com/techniques/forcing-chains) |
| Last resort | Brute Force: takes one digit from a solution found by backtracking |

Unique Rectangle and BUG+1 [rely on the puzzle having exactly one solution](https://cyrusjavan.com/posts/solving-with-uniqueness/). The solver checks that first, and skips them otherwise.

The solver solves all 2,118 puzzles in [`tests/fixtures`](tests/fixtures) without brute force.

## Changes since sudoku-solver

- Every technique returns a `Step` that explains the move, instead of only changing the puzzle. `solve_step()` makes one move and returns it.
- New techniques: Unique Rectangle (types 1, 2 and 4), BUG+1, Skyscraper, Two-String Kite, XY-Wing, XYZ-Wing, W-Wing, Simple Colouring, Jellyfish, XY-Chain and Forcing Chains.
- Swordfish could loop forever, and missed a swordfish with three candidates in a line.
- Naked Pairs took two cells with the same single candidate for a pair.
- Brute force is a fast search now, and tells whether a puzzle has one solution.
- A grid with the wrong shape or a digit that appears twice raises `SudokuError`.
- `repr()` of a puzzle no longer prints, and importing the package no longer configures logging.
- The scraper for test puzzles had saved empty files since March 2025, because it needed `lxml`. It works again.
- The import paths of the strategies changed: import them from `sudoku_solver_tim.strategies`.

## Development

```bash
make test                                       # the unit tests
SOUNDNESS_EVERY=1 uv run pytest tests/test_soundness.py  # check every move on all 2,118 puzzles
LIVE_OCR=1 uv run pytest tests/test_example_photos.py    # read the example photos with Codex
```

## Photo credits

The example photos in [`webapp/static/examples`](webapp/static/examples) are copies of the photos below, some scaled down, without their metadata. Each keeps its own licence, which covers the photo and not the printed puzzle in it.

| Photo | Author | Licence |
| --- | --- | --- |
| [Blue pen](webapp/static/examples/blue-pen.jpg): [Sudokunotready.jpg](https://commons.wikimedia.org/wiki/File:Sudokunotready.jpg) | Lowcarb23 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [Puzzle book](webapp/static/examples/puzzle-book.jpg): [Sudoku stumper](https://www.flickr.com/photos/johnjack/4264107363/) | Random McRandomhead | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| [Nearly done](webapp/static/examples/nearly-done.jpg): [Sudoku - Yuki](https://www.flickr.com/photos/53771866@N05/6485785559/) | nist6ss | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) |
| [Hand-drawn](webapp/static/examples/hand-drawn.jpg): [Sudoku Versuch 01.jpg](https://commons.wikimedia.org/wiki/File:Sudoku_Versuch_01.jpg) | Anton-kurt | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Two thirds in](webapp/static/examples/printout.jpg): [Sudoku](https://www.flickr.com/photos/zimpenfish/24487138/) | zimpenfish | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) |
| [The Times](webapp/static/examples/the-times.jpg): [SU DOKU](https://www.flickr.com/photos/psd/5292852/) | psd | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| [Just started](webapp/static/examples/just-started.jpg): [Sudoku stumper](https://www.flickr.com/photos/johnjack/4264107415/) | Random McRandomhead | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| [Newspaper](webapp/static/examples/newspaper.jpg): [20190707_Sudoku](https://www.flickr.com/photos/alfreddiem/48223140246/) | Tauralbus | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| [Hotel card](webapp/static/examples/hotel-card.jpg): [Solve the Sudoku for Free Beer!](https://www.flickr.com/photos/elpadawan/4203091160/) | elPadawan | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) |

The code is licensed under [GPL-3.0](LICENSE).
