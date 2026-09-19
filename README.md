# wordfreq-cli

A small word frequency counter I wrote while learning how to combine plain
Python with sqlite3. It reads text files, counts lowercase words and prints
the top N. Ties are broken alphabetically so the output is stable between runs.

## What it does

- Tokenises with a small regex: letters, digits and inner apostrophes
- Lowercases everything, so `SSH` and `ssh` land in the same bucket
- Sorts by count descending, then by word ascending for stable ties
- Stores each run in a sqlite database so you can compare later
- `--json` prints a machine readable list instead of aligned columns
- `--top` accepts zero and simply prints nothing

## Edge cases I hit

- Files that are not valid UTF-8 are decoded with `errors="replace"`
- A missing path raises a clear error instead of a traceback
- Empty files simply contribute no words
- A blank `--label` is rejected before anything is written

## Usage

```sh
python -m wordfreq.cli notes/*.txt --top 20
```

```
  42  ssh
  31  host
  27  port
  19  identityfile
```

Add `--db runs.sqlite3` to keep the counts around:

```sh
python -m wordfreq.cli notes/*.txt --top 10 --db runs.sqlite3 --label ssh-notes
```

## Caveats

- One run is one snapshot; there is no incremental merge yet
- Punctuation other than the inner apostrophe splits words
- Very large files are read whole, not streamed

## Tests

```sh
python -m unittest discover -s tests
```
