import re


def _parts(number):
    matches = list(re.finditer(r"[0-9]+", number))
    if not matches:
        return None
    match = matches[-1]
    # Recognise the common sequence/year format, e.g. 0042/2026.
    if (len(matches) > 1 and re.fullmatch(r"(?:19|20)[0-9]{2}", match.group())
            and not re.fullmatch(r"(?:19|20)[0-9]{2}", matches[-2].group())):
        match = matches[-2]
    return number[:match.start()], match.group(), number[match.end():]


def suggest_number(numbers):
    numbers = list(numbers)
    taken = set(numbers)
    for number in numbers:
        parts = _parts(number)
        if parts is None:
            continue
        prefix, digits, suffix = parts
        pattern = re.compile(re.escape(prefix) + r"([0-9]+)" + re.escape(suffix))
        sequence = max(int(match.group(1)) for value in numbers
                       if (match := pattern.fullmatch(value))) + 1
        width = len(digits) if digits.startswith("0") else 0
        return f"{prefix}{str(sequence).zfill(width)}{suffix}"

    sequence = 1
    while str(sequence) in taken:
        sequence += 1
    return str(sequence)
