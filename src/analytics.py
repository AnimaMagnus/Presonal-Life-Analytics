from datetime import timedelta


def current_streak(dates, today):
    days = set(dates)
    day = today if today in days else today - timedelta(days=1)
    streak = 0
    while day in days:
        streak += 1
        day -= timedelta(days=1)
    return streak


def longest_streak(dates):
    best = run = 0
    previous = None
    for day in sorted(set(dates)):
        if previous is not None and day - previous == timedelta(days=1):
            run += 1
        else:
            run = 1
        best = max(best, run)
        previous = day
    return best


def progress_ratio(current, target):
    target = float(target)
    if target <= 0:
        return 0.0
    return max(0.0, min(float(current) / target, 1.0))


def trophy_for(current, target):
    current, target = float(current), float(target)
    if target <= 0:
        return None
    if current >= target:
        return "gold"
    if current * 100 >= target * 80:
        return "silver"
    if current * 100 >= target * 50:
        return "bronze"
    return None