# Maintainability Index & Class Cohesion

CodeAtlas `0.3.0` introduces module-level Maintainability Index (MI) and AST-based class cohesion metrics.

## Maintainability Index (0–100)

For each module, CodeAtlas tokenizes operators and operands to compute an approximate Halstead Volume $V$, combines it with SLOC and total cyclomatic complexity $CC$, and normalizes the standard Maintainability Index onto a `0..100` scale:

$$MI = \max\left(0, \min\left(100, \frac{171 - 5.2 \ln V - 0.23 \cdot CC - 16.2 \ln(\text{SLOC})}{171} \times 100\right)\right)$$

Higher scores indicate shorter, lower-complexity, easier-to-maintain modules. You can enforce a project-wide floor in CI with `--min-mi 20` (typical multi-function modules score `25–65`, while small focused modules score `65–100`).

## Class Cohesion (LCOM4-Style)

For every class definition, CodeAtlas inspects `self.<attr>` accesses across non-dunder methods and computes the number of connected method components (`lcom_components`):

- `lcom_components = 1`, `cohesion_score = 1.0`: All methods collaborate on shared instance state (cohesive design).
- `lcom_components > 1`, `cohesion_score = 1 / lcom_components`: Disjoint groups of methods operate on unrelated attributes, signaling a candidate class split.
