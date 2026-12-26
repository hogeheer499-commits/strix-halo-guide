"""Print the synthetic December 25 prompts without running a model."""
import json
import random

PROMPTS = dict(
    code='Write a Python function `merge_intervals(intervals)` that merges overlapping closed intervals and returns them sorted. Include a short docstring and no explanation outside the code.',
    short='In two sentences, explain what unified memory means on a laptop chip.',
    prose='Write a calm 180-word paragraph about a ferry crossing at dawn, in plain English.')


PEOPLE = ('Anna', 'Bas', 'Cem', 'Daan', 'Eva')
PLACES = 'archive basement canteen reception workshop warehouse garage office'.split()
THINGS = 'ladder projector kettle trolley scanner heater cabinet toolbox lamp printer'.split()


def document(person, round_, seed):
    r = random.Random(f'{seed}-{person}-{round_}')
    number = f'{person[0]}{r.randrange(10**5, 10**6)}'
    lines = [f'Entry {i}: the {r.choice(THINGS)} in the {r.choice(PLACES)} was checked on day {r.randrange(1, 29)} by employee {r.randrange(100, 999)}; next check in {r.randrange(2, 20)} weeks.' for i in range(1, 171)]
    lines.insert(r.randrange(20, 150), f'Note: the file number of {person} is {number}.')
    return number, f'Office log of {person}, part {round_}.\n' + '\n'.join(lines)


if __name__ == "__main__":
    print(json.dumps(PROMPTS))
    for start in ("1", "2", "3"):
        for round_ in (1, 2, 3):
            for person in PEOPLE:
                number, text = document(person, round_, start)
                prompt = text + f"\n\nWhat is the file number of {person}? Start with that number, then summarise this log in about 150 words."
                print(json.dumps(dict(start=int(start), round=round_, person=person, number=number, prompt=prompt)))
