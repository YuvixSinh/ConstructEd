"""Original, locally marked parallel-form maths checks. Freeze v1 once deployed.

These forms have a common skill blueprint, not statistically equated difficulty.
Only the server receives answer keys until the learner finishes all three forms.
"""
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
import random

VERSION = "v1"
FORMS = ("A", "B", "C")
TOPICS = {
    "ks3-fractions": {"topic": "Fractions", "subject": "maths", "level": "foundation"},
    "ks3-algebra": {"topic": "Algebra", "subject": "maths", "level": "foundation"},
    "gcse-fractions": {"topic": "Fractions", "subject": "maths", "level": "standard"},
    "gcse-linear-equations": {"topic": "Linear equations", "subject": "maths", "level": "standard"},
    "a-level-differentiation": {"topic": "Differentiation", "subject": "maths", "level": "challenge"},
}


@lru_cache(maxsize=1)
def curriculum_bank():
    """Load the original short checks. Each group is a three-form skill."""
    paths = [Path(__file__).parent / "data" / name for name in (
        "outcome_curriculum_v1.psv", "outcome_curriculum_v1_supplement.psv",
        "outcome_curriculum_v1_social.psv", "outcome_curriculum_v1_languages.psv")]
    groups = {}
    current = None
    levels = {"foundation": "ks3", "standard": "gcse", "challenge": "a-level"}
    for path in paths:
        current = None
        for raw in path.read_text(encoding="utf-8").splitlines():
            if not raw or raw.startswith("#"):
                continue
            if raw.startswith("@"):
                subject, level, topic = raw[1:].split("|")
                slug = topic.lower().replace(" ", "-")
                ident = f"{subject}-{levels[level]}-{slug}"
                if ident in groups:
                    raise ValueError(f"Duplicate outcome topic: {ident}")
                current = groups[ident] = {"topic": topic, "subject": subject, "level": level, "items": []}
            else:
                fields = raw.split("|")
                if current is None or len(fields) != 5 or len(set(fields[1:4])) != 3:
                    raise ValueError(f"Invalid outcome question: {raw}")
                current["items"].append(fields)
    for group in groups.values():
        if len(group["items"]) != 9:
            raise ValueError(f"Outcome topic requires nine questions: {group['topic']}")
    return groups


for _id, _group in curriculum_bank().items():
    TOPICS[_id] = {key: _group[key] for key in ("topic", "subject", "level")}


def question_count(topic):
    return 3 if topic in curriculum_bank() else 6


def fraction(value):
    value = Fraction(value)
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


def numeric(prompt, answer, alternatives, explanation):
    return prompt, fraction(answer), [fraction(n) for n in alternatives], explanation


def fraction_items(i):
    a, b = [(6, 9), (8, 20), (10, 14)][i]
    x, y = [(2, 3), (3, 4), (4, 5)][i]
    z, w = [(1, 4), (2, 5), (3, 7)][i]
    left, right = Fraction(x, y), Fraction(z, w)
    product = left * right
    amount = [36, 45, 55][i]
    return [
        numeric(f"Simplify {a}/{b} fully.", Fraction(a, b), [Fraction(a, b + 1), Fraction(a - 1, b), Fraction(b, a)], f"Divide numerator and denominator by {a // Fraction(a, b).numerator}."),
        numeric(f"Calculate {x}/{y} + {z}/{w}.", left + right, [left - right, left * right, Fraction(x + z, y + w)], "Use a common denominator, then add the numerators."),
        numeric(f"Calculate 1 − {z}/{w}.", 1 - right, [right, 1 + right, Fraction(1, w)], "Write 1 with the same denominator and subtract."),
        numeric(f"Calculate {x}/{y} × {z}/{w}.", product, [left + right, left / right, Fraction(x + z, y + w)], "Multiply numerators and denominators, then simplify."),
        numeric(f"Calculate {x}/{y} ÷ {z}/{w}.", left / right, [product, right / left, left - right], "Multiply by the reciprocal of the second fraction."),
        numeric(f"Find {x}/{y} of {amount}.", left * amount, [Fraction(amount, y), amount * y, amount - x], "Divide the amount by the denominator, then multiply by the numerator."),
    ]


def equation_items(i):
    a, b, c = [(3, 4, 7), (4, 5, 9), (5, 6, 11)][i]
    return [
        numeric(f"Solve x + {b} = {c + b}.", c, [c + b, c - b, b], f"Subtract {b} from both sides."),
        numeric(f"Solve {a}x = {a * c}.", c, [a * c, c - a, Fraction(c, a)], f"Divide both sides by {a}."),
        numeric(f"Solve {a + 2}x + {b} = 2x + {b + a * c}.", c, [c + b, c - a, Fraction(a * c, a + 2)], f"Subtract 2x and {b}, then divide by {a}."),
        numeric(f"Solve {a}(x + {b}) = {a * (c + b)}.", c, [c + b, c - b, a * c], f"Divide by {a}, then subtract {b}."),
        numeric(f"Solve x/{a} + {b} = {c + b}.", a * c, [c, Fraction(c, a), a * c + b], f"Subtract {b}, then multiply by {a}."),
        numeric(f"A taxi charges £{b} plus £{a} per mile. The fare is £{b + a * c}. How many miles were travelled?", c, [c + b, c - a, a * c], f"Subtract the fixed charge of £{b}, then divide by £{a}."),
    ]


def ks3_fraction_items(i):
    d, a, b, amount = [(8, 2, 3, 24), (10, 3, 4, 30), (12, 4, 5, 36)][i]
    return [
        numeric(f"Calculate {a}/{d} + {b}/{d}.", Fraction(a+b, d),
                [Fraction(a+b, 2*d), Fraction(b-a, d), Fraction(a+b+1, d)], "Add the numerators and keep the denominator."),
        numeric(f"Calculate {b}/{d} − {a}/{d}.", Fraction(b-a, d),
                [Fraction(a+b, d), Fraction(b-a, 2*d), Fraction(b, d)], "Subtract the numerators and keep the denominator."),
        numeric(f"Find {a}/{d} of {amount}.", Fraction(a*amount, d),
                [Fraction(amount, d), a*amount, amount-a], "Divide by the denominator and multiply by the numerator."),
        numeric(f"Complete {a}/{d} = ?/{2*d}. Give the missing numerator.", 2*a,
                [a, 2*d, a+2], "Multiply the numerator and denominator by the same number."),
        numeric(f"Simplify {2*a}/{2*d}.", Fraction(a, d),
                [Fraction(a, 2*d), Fraction(2*a, d), Fraction(d, a)], "Divide numerator and denominator by their greatest common factor."),
        numeric(f"A class has {amount} pupils. What is one {d}th of the class? Give the number of pupils.",
                Fraction(amount, d), [amount*d, amount-d, Fraction(amount, a)], "Divide the total by the number of equal groups."),
    ]


def ks3_algebra_items(i):
    a, b, c = [(2, 3, 6), (3, 4, 8), (4, 5, 10)][i]
    return [
        numeric(f"Solve x + {b} = {b+c}.", c, [b+c, c-b, b], f"Subtract {b} from both sides."),
        numeric(f"Solve {a}x = {a*c}.", c, [a*c, c-a, Fraction(c, a)], f"Divide both sides by {a}."),
        numeric(f"If x = {c}, calculate x + {a}.", c+a, [c*a, c-a, c], "Substitute the value of x."),
        numeric(f"If x = {a}, calculate {b}x.", a*b, [a+b, b-a, a*b+1], "Multiply the coefficient by the value of x."),
        numeric(f"Solve x − {b} = {c}.", c+b, [c-b, c, b], f"Add {b} to both sides."),
        numeric(f"A number is multiplied by {a} and then {b} is added. The result is {a*c+b}. What is the number?",
                c, [a*c, c+b, c-a], f"Subtract {b}, then divide by {a}."),
    ]


def differentiation_items(i):
    n, a, b, v = [(3, 2, 1, 2), (4, 3, 2, 3), (5, 4, 3, 4)][i]
    return [
        (f"Differentiate x^{n} with respect to x.", f"{n}x^{n-1}", [f"x^{n-1}", f"{n}x^{n}", f"{n-1}x^{n}"], "Apply the power rule."),
        (f"Differentiate ({a}x + {b})^{n}.", f"{a*n}({a}x + {b})^{n-1}", [f"{n}({a}x + {b})^{n-1}", f"{a*n}({a}x + {b})^{n}", f"{a}({a}x + {b})^{n-1}"], "Differentiate the outer power and multiply by the derivative of the inner expression."),
        (f"Differentiate x^{n} + {a}x.", f"{n}x^{n-1} + {a}", [f"{n}x^{n-1} + {a}x", f"x^{n-1} + {a}", f"{n}x^{n} + {a}"], "Differentiate each term separately."),
        (f"Differentiate x^{n}(x + {b}).", f"({n+1})x^{n} + {n*b}x^{n-1}", [f"{n}x^{n-1} + 1", f"{n+1}x^{n} + {b}x^{n-1}", f"{n}x^{n} + {n*b}x^{n-1}"], "Expand the product first, then apply the power rule."),
        (f"Find the x-coordinate of the stationary point of y = x² − {2*a}x + {b}.", str(a), [str(2*a), str(-a), str(b)], f"Set 2x − {2*a} equal to zero."),
        numeric(f"Find the gradient of y = x^{n} at x = {v}.", n * v ** (n-1), [v ** n, n * v ** n, (n-1) * v ** (n-1)], "Differentiate using the power rule, then substitute the given x value."),
    ]


@lru_cache(maxsize=128)
def questions(topic, form, version=VERSION):
    if version != VERSION or topic not in TOPICS or form not in FORMS:
        raise ValueError("Unknown outcome check bank")
    index = FORMS.index(form)
    if topic in curriculum_bank():
        result = []
        items = curriculum_bank()[topic]["items"]
        for skill in range(3):
            prompt, correct, wrong1, wrong2, explanation = items[skill * 3 + index]
            options = [correct, wrong1, wrong2]
            random.Random(f"{version}:{topic}:{form}:{skill}").shuffle(options)
            result.append({"id": f"{form}{skill + 1}", "prompt": prompt, "options": options,
                           "correct_index": options.index(correct), "explanation": explanation})
        return result
    items = {"ks3-fractions": ks3_fraction_items, "ks3-algebra": ks3_algebra_items,
             "gcse-fractions": fraction_items, "gcse-linear-equations": equation_items,
             "a-level-differentiation": differentiation_items}[topic](index)
    result = []
    for skill, (prompt, correct, wrong, explanation) in enumerate(items):
        # Some numeric distractors coincide for particular parameters. Fill with
        # distinct nearby values; every item always has exactly four choices.
        options = list(dict.fromkeys([correct, *wrong]))
        if len(options) < 4:
            for offset in range(1, 12):
                try:
                    candidate = fraction(Fraction(correct) + offset)
                except ValueError:
                    break
                if candidate not in options:
                    options.append(candidate)
                if len(options) == 4:
                    break
        options = options[:4]
        if len(options) != 4:
            raise ValueError("Outcome check needs four distinct choices")
        random.Random(f"{version}:{topic}:{form}:{skill}").shuffle(options)
        result.append({"id": f"{form}{skill + 1}", "prompt": prompt, "options": options,
                       "correct_index": options.index(correct), "explanation": explanation})
    return result
