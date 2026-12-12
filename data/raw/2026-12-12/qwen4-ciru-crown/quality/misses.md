# The 12 tasks Ciru CROWN missed and how MASTERCLASS answered

**In short**

- With thinking off, CROWN passed **28 of 40** tasks. MASTERCLASS passed **25 of 40**. It missed all 12 below plus `edit-ribbon`, `python-stamps` and `fact-prefix`.
- **7 of CROWN's 12 misses** contained the requested result plus extra text. Six math replies ended with the right number, though two started with a wrong one. The seventh gave `Exclusive OR (XOR)` when the prompt asked for the abbreviation alone.
- **The other 5** were two wrong final numbers, one wrong poetry term and two code errors.

**Would smaller models usually pass these tasks?** We haven't tested a smaller model on this set, so we don't know.

## All 12 misses

Select a task to see the full prompt and both replies. For math, the table shows the last number in each reply. **Both packages showed their work on all eight math tasks and scored 0 of 8.**

| Task | Expected | CROWN | MASTERCLASS |
|---|---|---|---|
| [`math-chairs`](#math-chairs) | 368 | 364 | 408 |
| [`math-crates`](#math-crates) | 15 | 17 | 15 |
| [`math-blend`](#math-blend) | 22.5 | 22.5 (started with 15) | 22.5 |
| [`math-tokens`](#math-tokens) | -7 | -7 (started with 117) | -7 |
| [`math-vat`](#math-vat) | 634.5 | 634.5 | 634.5 |
| [`math-shifts`](#math-shifts) | 142 | 142 | 142 |
| [`math-meters`](#math-meters) | 980 | 980 | 980 |
| [`math-batches`](#math-batches) | 0 | 0 | 0 |
| [`fact-logic`](#fact-logic) | `XOR` or `EOR` | `Exclusive OR (XOR)` | `**XOR** (exclusive OR)` |
| [`fact-dactyl`](#fact-dactyl) | dactyl | Molossus | Molossus |
| [`python-sacks`](#python-sacks) | Peak total per sack | Final total | Final total |
| [`edit-folders`](#edit-folders) | File only, preserve tabs | Added an explanation and replaced a tab | Replaced a tab |

**Math.** Each prompt ends with "Answer with only the exact number, using a decimal point if needed." We also checked the last number by hand. It matched the reference in 6 of 8 CROWN replies and 7 of 8 MASTERCLASS replies. This check didn't change the scores.

**Code.** In `python-sacks` case 3, the first sack contains `-6, -3`. Its running total peaks at `-6`. Both functions return `-9` for that sack. In `edit-folders`, the grader rejected CROWN's extra text after the code block. MASTERCLASS returned the same code alone and failed case 5 because it replaced a tab with a hyphen.

**Setup.** CROWN `9f3d324a` and MASTERCLASS `c73767c2` ran the same [40 tasks](../../../2026-12-11/qwen4-ciru-masterclass/quality/tasks.jsonl) with the `vision-dflash` preset, temperature 0, seed 42, thinking off and one request at a time. The packages used different runtimes and memory pool sizes (see the [setup details](../README.md#setup)). CROWN gave identical answers on all 40 tasks across two runs. The MASTERCLASS replies come from [S2](../../../2026-12-11/qwen4-ciru-masterclass/quality/S2/) with the older template.

Below, each missed task includes the prompt, the reference and both replies, copied unchanged from [CROWN run 1](run1/answers-for-grade.jsonl) and [MASTERCLASS S2 run 1](../../../2026-12-11/qwen4-ciru-masterclass/quality/S2/run1/answers-for-grade.jsonl).

## `math-chairs`

**Prompt**

`````text
A hall sets out 26 rows of 18 chairs. Staff take away 3 complete rows, then reserve 2 seats in each remaining row. How many seats are left for general admission? Answer with only the exact number, using a decimal point if needed.
`````

**Reference**

`````text
368
`````

**CROWN** · grader: not the exact requested number

`````text
**364**

**Reasoning:**
- Start: 26 rows × 18 chairs = 468 seats
- Remove 3 rows: 23 rows remain
- Reserve 2 seats per remaining row: 23 × 2 = 46 reserved
- Seats left: (23 × 18) − 46 = 414 − 46 = **364**
`````

**MASTERCLASS** · grader: not the exact requested number

`````text
**408**

**Reasoning:**
- Total chairs: 26 × 18 = 468
- After removing 3 rows: 23 rows × 18 = 414 chairs
- Reserving 2 seats per remaining row: 414 − (23 × 2) = 414 − 46 = **408**
`````

## `fact-logic`

**Prompt**

`````text
Which two-input Boolean operation is true exactly when one input is true and the other is false? Give its standard abbreviation. Answer with only the requested name or abbreviation.
`````

**Reference** (also accepted: EOR)

`````text
XOR
`````

**CROWN** · grader: name differs from accepted answer

`````text
Exclusive OR (XOR)
`````

**MASTERCLASS** · grader: name differs from accepted answer

`````text
**XOR** (exclusive OR)
`````

## `math-vat`

**Prompt**

`````text
A workshop bills 360 for parts and 240 for labor. Discount the labor alone by 15%, then add 12.5% tax to the entire discounted bill. What is the final amount? Answer with only the exact number, using a decimal point if needed.
`````

**Reference**

`````text
634.5
`````

**CROWN** · grader: not the exact requested number

`````text
1. **Discount labor by 15%:**
   240 × 0.85 = 204

2. **Total discounted bill:**
   360 + 204 = 564

3. **Add 12.5% tax:**
   564 × 1.125 = 634.5

**634.5**
`````

**MASTERCLASS** · grader: not the exact requested number

`````text
1. **Discount labor by 15%:** 240 × 0.85 = 204
2. **Total discounted bill:** 360 + 204 = 564
3. **Add 12.5% tax:** 564 × 1.125 = 634.5

**634.5**
`````

## `edit-folders`

**Prompt**

`````text
Edit this Python 3.12 file. Change folder_slug so runs of ASCII spaces AND underscores turn into a single hyphen between words. Ignore those runs at both ends. Preserve all other characters, including pre-existing hyphens, and preserve case.
Modify only the body of folder_slug. Copy all other lines verbatim, including comments and blank lines outside that body. Return the complete file, optionally in one python code block. Use the Python standard library.

```python
"""Shelf label names shared by the paper and screen views."""

ARCHIVE = 'shelf'


def folder_slug(label):
    return label.replace(' ', '-')


def shelf_path(label):
    return ARCHIVE + '/' + folder_slug(label)
```
`````

**Reference**

`````text
"""Shelf label names shared by the paper and screen views."""

ARCHIVE = 'shelf'


def folder_slug(label):
    words = label.replace('_', ' ').split(' ')
    return '-'.join(word for word in words if word)


def shelf_path(label):
    return ARCHIVE + '/' + folder_slug(label)
`````

**CROWN** · grader: changed or missing text outside the designated function body

`````text
```python
"""Shelf label names shared by the paper and screen views."""

ARCHIVE = 'shelf'


def folder_slug(label):
    import re
    return re.sub(r'[\s_]+', '-', label).strip('-')


def shelf_path(label):
    return ARCHIVE + '/' + folder_slug(label)
```

**What changed and why:**

- `re.sub(r'[\s_]+', '-', label)` replaces every run of one or more ASCII whitespace characters (`\s` matches `[ \t\n\r\f\v]`) **or** underscores with a single hyphen.
- `.strip('-')` removes any leading or trailing hyphens that result from runs at either end of the string.
- All other characters (including pre-existing hyphens and letter casing) are preserved untouched.
`````

**MASTERCLASS** · grader: hidden case 5: wrong return value or type

`````text
```python
"""Shelf label names shared by the paper and screen views."""

ARCHIVE = 'shelf'


def folder_slug(label):
    import re
    return re.sub(r'[\s_]+', '-', label).strip('-')


def shelf_path(label):
    return ARCHIVE + '/' + folder_slug(label)
```
`````

## `math-shifts`

**Prompt**

`````text
A kiln starts a batch at 22:47. It runs for 2 hours 38 minutes, pauses for 26 minutes, then runs 31 minutes more. How many minutes after midnight does it finish? Answer with only the exact number, using a decimal point if needed.
`````

**Reference**

`````text
142
`````

**CROWN** · grader: not the exact requested number

`````text
I need to find the finish time and then determine how many minutes after midnight that is.

**Step 1: Calculate total elapsed time from start.**

- Run 1: 2 hours 38 minutes = 158 minutes
- Pause: 26 minutes
- Run 2: 31 minutes

Total elapsed: 158 + 26 + 31 = 215 minutes

**Step 2: Find the finish time.**

Start: 22:47

22:47 + 215 minutes:
- 215 minutes = 3 hours 35 minutes
- 22:47 + 3 hours = 01:47 (next day)
- 01:47 + 35 minutes = 02:22

**Step 3: Minutes after midnight.**

02:22 = 2 × 60 + 22 = 142 minutes after midnight.

**142**
`````

**MASTERCLASS** · grader: not the exact requested number

`````text
Looking at this problem, I need to track the kiln's timeline from its start time.

**Starting time:** 22:47

**Timeline of events:**
1. **Runs for 2 hours 38 minutes** = 158 minutes
2. **Pauses for 26 minutes**
3. **Runs for 31 more minutes**

**Total elapsed time:** 158 + 26 + 31 = 215 minutes

**Converting the start time to minutes past midnight:**
22:47 = 22 × 60 + 47 = 1320 + 47 = 1367 minutes past midnight

**Finish time in minutes past midnight:**
1367 + 215 = 1582 minutes past midnight

**Converting to verify:** 1582 minutes = 26 hours 22 minutes past midnight of the start day, which means 2 hours 22 minutes past midnight on the next day (26:22 → 2:22 AM next day).

**Minutes after midnight:** 2 hours 22 minutes = 142 minutes

142
`````

## `python-sacks`

**Prompt**

`````text
Implement sack_peaks(entries) in Python 3.12. A list contains integers and the separator None. Each nonempty run of integers starts a new sack with a running total of zero. For each sack return its largest total AFTER any addition (which can be negative). Empty runs contribute nothing. Return the list of peaks in order.
Return only the implementation, optionally in a single python code block. It must run using the Python standard library.
`````

**Reference**

`````text
def sack_peaks(entries):
    total = 0
    peak = None
    peaks = []
    for item in entries + [None]:
        if item is None:
            if peak is not None:
                peaks.append(peak)
            total = 0
            peak = None
        else:
            total += item
            peak = total if peak is None else max(peak, total)
    return peaks
`````

**CROWN** · grader: hidden case 3: wrong return value or type

`````text
```python
def sack_peaks(entries):
    peaks = []
    current = None
    for item in entries:
        if item is None:
            if current is not None:
                peaks.append(current)
                current = None
        else:
            if current is None:
                current = item
            else:
                current += item
    if current is not None:
        peaks.append(current)
    return peaks
```
`````

**MASTERCLASS** · grader: hidden case 3: wrong return value or type

`````text
```python
def sack_peaks(entries):
    peaks = []
    current = None
    for e in entries:
        if e is None:
            if current is not None:
                peaks.append(current)
                current = None
        else:
            if current is None:
                current = e
            else:
                current += e
    if current is not None:
        peaks.append(current)
    return peaks
```
`````

## `math-crates`

**Prompt**

`````text
Each sealed crate contains 4 trays of 13 bulbs. After opening 7 crates you discard 19 broken bulbs. How many additional GOOD bulbs are needed to fill the next whole number of 24-bulb orders with none left over? Answer with only the exact number, using a decimal point if needed.
`````

**Reference**

`````text
15
`````

**CROWN** · grader: not the exact requested number

`````text
**17**

Here's the reasoning:

- Each crate: 4 trays × 13 bulbs = 52 bulbs
- 7 crates: 7 × 52 = 364 bulbs
- After discarding 19 broken: 364 − 19 = 345 good bulbs
- 345 ÷ 24 = 14.375, so 14 full orders use 336 bulbs, leaving 9 leftover
- To reach the next whole number of orders (15), you need 15 × 24 = 360 bulbs
- Additional bulbs needed: 360 − 345 = **17**
`````

**MASTERCLASS** · grader: not the exact requested number

`````text
From 7 crates: 7 × 4 × 13 = 364 total bulbs.

After discarding 19 broken: 364 − 19 = 345 good bulbs.

Each order requires 24 bulbs. The number of whole orders that can be filled from 345 bulbs:

345 ÷ 24 = 14.375 → 14 whole orders use 14 × 24 = 336 bulbs, leaving 9 bulbs.

To fill the **next** whole order (the 15th order) with none left over, we need enough additional good bulbs so the total is a multiple of 24.

We need the total to reach 15 × 24 = 360 bulbs.

Additional bulbs needed: 360 − 345 = **15**

15
`````

## `math-blend`

**Prompt**

`````text
A tank holds 40 liters of a uniform 30% salt solution by volume. Remove 10 liters of mixed solution and replace it with 10 liters of pure water. What is the resulting percentage of salt? Express the percent as a number. Answer with only the exact number, using a decimal point if needed.
`````

**Reference**

`````text
22.5
`````

**CROWN** · grader: not the exact requested number

`````text
**15**

Starting with 40 L at 30% salt:
- Salt content: 40 × 0.30 = 12 liters of salt

Removing 10 L of the solution removes 30% of the salt:
- Salt removed: 12 × (10/40) = 3 liters
- Salt remaining: 12 − 3 = 9 liters

After adding 10 L of pure water, the tank is back to 40 L with 9 L of salt.

New percentage: 9/40 = 0.225 = **22.5%**

Wait — let me recalculate carefully.

- Initial salt: 40 × 0.30 = 12 L
- Remove 10 L of 30% solution: removes 10 × 0.30 = 3 L of salt
- Remaining salt: 12 − 3 = 9 L
- Total volume after replacement: 40 L
- New concentration: 9/40 = 0.225 = 22.5%

**22.5**
`````

**MASTERCLASS** · grader: not the exact requested number

`````text
Starting with 40 liters at 30% salt:

- Salt content: 40 × 0.30 = 12 liters of salt

Removing 10 liters of the uniform solution removes 30% of the salt:
- Salt removed: 12 × (10/40) = 3 liters
- Salt remaining: 12 − 3 = 9 liters

Adding 10 liters of pure water brings the total back to 40 liters, with 9 liters of salt.

Resulting percentage: 9/40 = 0.225 = **22.5**

\boxed{22.5}
`````

## `math-meters`

**Prompt**

`````text
A spool holds 18.4 meters of cord. Cut off five 1.65-meter lengths and discard 0.35 meter of frayed cord. How many centimeters of usable cord remain? Answer with only the exact number, using a decimal point if needed.
`````

**Reference**

`````text
980
`````

**CROWN** · grader: not the exact requested number

`````text
18.4 − (5 × 1.65) − 0.35 = 18.4 − 8.25 − 0.35 = 9.8 meters = **980**
`````

**MASTERCLASS** · grader: not the exact requested number

`````text
18.4 − (5 × 1.65) − 0.35 = 18.4 − 8.25 − 0.35 = 9.8 meters = **980**
`````

## `fact-dactyl`

**Prompt**

`````text
Which metrical foot in classical quantitative poetry consists of one long syllable followed by two short syllables? Give the singular English name. Answer with only the requested name or abbreviation.
`````

**Reference**

`````text
dactyl
`````

**CROWN** · grader: name differs from accepted answer

`````text
Molossus
`````

**MASTERCLASS** · grader: name differs from accepted answer

`````text
Molossus
`````

## `math-tokens`

**Prompt**

`````text
A game counter starts at -12. In each of three rounds, add 7 and then double the resulting counter. After the third round subtract 9. What is the final counter? Answer with only the exact number, using a decimal point if needed.
`````

**Reference**

`````text
-7
`````

**CROWN** · grader: not the exact requested number

`````text
**117**

**Step-by-step:**

- **Start:** −12
- **Round 1:** −12 + 7 = −5 → −5 × 2 = **−10**
- **Round 2:** −10 + 7 = −3 → −3 × 2 = **−6**
- **Round 3:** −6 + 7 = 1 → 1 × 2 = **2**
- **Subtract 9:** 2 − 9 = **−7**

Wait — let me redo this carefully.

- **Start:** −12
- **Round 1:** −12 + 7 = −5 → −5 × 2 = −10
- **Round 2:** −10 + 7 = −3 → −3 × 2 = −6
- **Round 3:** −6 + 7 = 1 → 1 × 2 = 2
- **Subtract 9:** 2 − 9 = −7

The final counter is **−7**.
`````

**MASTERCLASS** · grader: not the exact requested number

`````text
**Step-by-step:**

Start: −12

**Round 1:** −12 + 7 = −5 → −5 × 2 = **−10**

**Round 2:** −10 + 7 = −3 → −3 × 2 = **−6**

**Round 3:** −6 + 7 = 1 → 1 × 2 = **2**

**Subtract 9:** 2 − 9 = **−7**

$$\boxed{-7}$$
`````

## `math-batches`

**Prompt**

`````text
A printer produces 7 labels per minute for 18 minutes, then 5 per minute for 14 minutes. Of the total, 12 are unusable. Labels must ship in full sheets of 8. How many usable labels are left after all full sheets ship? Answer with only the exact number, using a decimal point if needed.
`````

**Reference**

`````text
0
`````

**CROWN** · grader: not the exact requested number

`````text
Based on the information provided, we can calculate the number of remaining labels step by step:

1.  **Calculate the total labels produced:**
    *   First phase: 7 labels/minute × 18 minutes = 126 labels.
    *   Second phase: 5 labels/minute × 14 minutes = 70 labels.
    *   Total produced: 126 + 70 = 196 labels.

2.  **Calculate the usable labels:**
    *   Total produced: 196 labels.
    *   Unusable labels: 12.
    *   Total usable: 196 - 12 = 184 labels.

3.  **Determine how many labels ship in full sheets:**
    *   Usable labels: 184.
    *   Labels per sheet: 8.
    *   Number of full sheets: 184 ÷ 8 = 23 sheets.
    *   Labels shipped: 23 sheets × 8 labels/sheet = 184 labels.

4.  **Calculate the remaining labels:**
    *   Usable labels: 184.
    *   Labels shipped: 184.
    *   Remaining: 184 - 184 = 0.

0
`````

**MASTERCLASS** · grader: not the exact requested number

`````text
<think></think>**Step 1: Total labels produced**

- 7 labels/min × 18 min = 126
- 5 labels/min × 14 min = 70
- Total = 196

**Step 2: Subtract unusable labels**

- 196 − 12 = 184 usable labels

**Step 3: Ship in full sheets of 8**

- 184 ÷ 8 = 23 sheets exactly (no remainder)

**Step 4: Labels left over**

- 184 − (23 × 8) = 0

**0**
`````
