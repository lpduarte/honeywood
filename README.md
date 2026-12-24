# The Honeywood File

H. B. Creswell's *The Honeywood File: An Adventure in Building* (1929) is a novel told
through the letters of a young architect, his client and his builder as a country house
goes up. This project sends those letters by email, one day at a time, on the calendar
day each was written: a letter dated 1st August, 1924 arrives on 1st August, 2026. The
book's years map to ours by adding 102, so the correspondence runs from June 2026 to
February 2028.

It is a private reading among a few friends. There is no way to subscribe.

## How it works

```
scan of the book → OCR → data/letters.json → hand-cleaned data/cleaned.json
                                               ├─ render_email.py → send.py → email
                                               └─ build_site.py   → site/   → archive
```

- **Data.** `data/letters.json` holds one record per letter (sender, recipient, date,
  body, Creswell's commentary). `data/cleaned.json` holds the proofread text and is
  merged over it. The letters are reproduced as printed, the book's own errors included.
- **Email.** `source/render_email.py` renders a day's letters as an email-safe page and
  `source/send.py` sends it, one message per recipient.
- **Archive.** `source/build_site.py` builds a calendar of the letters sent so far, with
  a reading page per day. Letters that have not been sent yet are not published.
- **Schedule.** A Cloudflare Worker (`worker/`) triggers the GitHub Actions workflow
  twice a day; the workflow sends the day's letters, rebuilds the archive and deploys it.
  The same Worker serves the unsubscribe link.

Two small additions sit under a letter where they apply, never inside its text: sums of
money in today's euros (`source/money.py`) and imperial measures in metric
(`source/metric.py`). They share a slip of their own with Creswell's notes, tucked under
the letter.

In the archive each correspondent writes on their own paper (`source/paper.py`). Part of
that comes from the book: the file is Spinlove's, so his own letters are the thin carbon
copies his office kept, and those he received are originals, creased from the envelope.

## Running it locally

Python 3 with the standard library is enough for everything below.

```
python3 source/test_data.py                          # validate the data
python3 source/send.py --date 2026-08-01 --dry-run   # write that day's email to /tmp, send nothing
python3 source/build_site.py                         # build the archive into ./site
```

`--date` takes the day of sending (2026-08-01), not the date in the book (1924-08-01).
Sending for real needs a `.env` with the mail and recipient-list credentials; see the
docstring of `source/send.py`.

## Privacy

Recipients' addresses are never in this repository. They live in a private gist, and
every message is addressed to one person only, with an individual unsubscribe link.

## Credits

The text is H. B. Creswell's. The idea of receiving the letters on their own dates comes
from Studio Kirkland's [Honeywood Daily](https://honeywooddaily.substack.com/).
