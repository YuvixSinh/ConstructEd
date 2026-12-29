# Typed linear working

The checker compares the solution sets of two consecutive equations locally using exact rational arithmetic. It supports one variable, `x`, integer and decimal constants, fractions, brackets, addition, subtraction, multiplication by constants and division by nonzero constants. It accepts implicit multiplication such as `3x` and `2(x + 1)`, and the symbols `−`, `×` and `÷`.

Examples of equivalent steps include `3x + 5 = 17` → `3x = 12` → `x = 4`, and `2(x + 3) = 10` → `x + 3 = 5`. Equations with no solution or infinitely many solutions are compared as such.

The checker marks a step questionable when supported equations have different solution sets. It marks unsupported notation uncertain. Powers, roots, other variables, inequalities, variable denominators and nonlinear expressions need review. Division immediately followed by implicit multiplication is ambiguous, so write `(1/2)x` or `1/2*x` instead of `1/2x`. Numeric literals are limited to 12 digits and equations to 180 characters.

A valid result means the adjacent equations have the same solution set within the supported notation. It does not verify the learner's stated operation or reasoning. After a questionable or uncertain step, later results are relative to the preceding line. Learners can edit their lines and check again, then reveal a question hint and an explanation on request.
