# Typed linear-equation working

The local checker compares the solution sets of successive equations in one
variable, `x`. It uses exact rational arithmetic, including for decimal
inputs. It supports addition, subtraction, multiplication, division by non-zero
constants, parentheses and common implicit multiplication such as `3x` and
`2(x + 1)`.

Use one equals sign per line. Write ambiguous divisions with parentheses,
such as `(x/2) + 1 = 3`. Expressions involving other variables, powers,
nonlinear products, variable denominators, unsupported symbols or division by
zero are marked uncertain. The learner can edit or remove a line and check again.

The first line with a different solution set is marked questionable. Later
lines are compared with their immediate predecessor so a carried-forward step
can be identified. A matching solution set establishes equivalence for the
supported expressions. It does not establish that the learner used a
particular operation or correctly explained their reasoning.

The checker runs in the browser without an AI request and does not award a
score. It does not recognise handwriting. Hints and explanations are optional.
