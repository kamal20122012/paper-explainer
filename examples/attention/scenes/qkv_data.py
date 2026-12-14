"""Shared running-example numbers for s04_qkv and s05_equation.

One source so the 2.48 score and the 59% weight are identical in both scenes.
All numbers are illustrative (hand-picked 4-dim vectors), not from a trained model.
"""

import numpy as np

WORDS = ["animal", "cross", "street", "it", "tired."]
IT_IDX = 3

# Queries for every word (row IT_IDX is the query of 'it').
QS = np.array([
    [0.4, 0.9, 0.1, -0.3],   # animal
    [0.8, -0.2, 0.6, 0.3],   # cross
    [-0.1, 0.7, 0.9, 0.2],   # street
    [1.2, 0.5, -0.4, 1.0],   # it
    [0.9, 0.3, -0.2, 0.5],   # tired
])
Q_IT = QS[IT_IDX]
KEYS = np.array([
    [1.0, 0.6, -0.2, 0.9],   # animal
    [-0.2, 0.5, 0.8, 0.1],   # cross
    [0.5, -0.4, 0.3, 0.2],   # street
    [0.3, 0.2, 0.1, 0.4],    # it
    [0.6, 0.1, -0.5, 0.3],   # tired
])
VALUES = np.array([
    [0.9, 0.2, 0.8, 0.1],
    [0.1, 0.9, 0.3, 0.6],
    [0.4, 0.1, 0.2, 0.9],
    [0.5, 0.5, 0.5, 0.2],
    [0.7, 0.3, 0.6, 0.1],
])
X_ANIMAL = np.array([0.7, -0.3, 0.9, 0.4])


def softmax(x):
    x = np.asarray(x, dtype=float)
    e = np.exp(x - x.max())
    return e / e.sum()


def percents(w):
    """Whole percents that sum to exactly 100 (largest remainder)."""
    raw = np.asarray(w) * 100
    fl = np.floor(raw).astype(int)
    for i in np.argsort(-(raw - fl))[: 100 - fl.sum()]:
        fl[i] += 1
    return fl


# The 'it' row: scores already at the scale the model uses (i.e. after ÷√d_k).
SCORES = KEYS @ Q_IT                   # animal 2.48, cross -0.21, street 0.48, it 0.82, tired 1.27
WEIGHTS = softmax(SCORES)              # 59 / 4 / 8 / 11 / 18 %
BLEND = WEIGHTS @ VALUES

# Full grid (every word's query against every key).
GRID = QS @ KEYS.T
GRID_W = np.vstack([softmax(r) for r in GRID])
OUT = GRID_W @ VALUES

# "wide" version: 'wide' has a different key, and (after earlier layers) 'it' asks a
# different question, so 'street' wins.
K_WIDE = np.array([0.1, 0.3, -0.4, 0.2])
Q_IT_WIDE = np.array([1.3, -1.3, 1.8, 0.6])
KEYS_WIDE = KEYS.copy()
KEYS_WIDE[4] = K_WIDE
SCORES_WIDE = KEYS_WIDE @ Q_IT_WIDE
WEIGHTS_WIDE = softmax(SCORES_WIDE)

# Unscaled demo for s05: with 64-number keys raw dot products are ~√64 = 8x larger.
D_K = 64
RAW_SCALE = np.sqrt(D_K)               # 8

assert abs(SCORES[0] - 2.48) < 1e-9
assert int(np.argmax(WEIGHTS_WIDE)) == 2
