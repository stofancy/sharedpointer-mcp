"""Port intake in a front three-quarter view, drawn as two sets of pen paths."""


def _areas(p, colour, *paths):
    for shape in paths:
        p.path(shape, c=None, fill=colour)


def _lines(p, colour, width, *paths):
    for shape in paths:
        p.path(shape, c=colour, w=width)


# The continuation of the airframe is cropped at the freehand break on the right.
_ROOT = (
    "M 10 48 L 162 24 Q 240 16 325 15 L 461 6 L 466 14 L 462 22 "
    "L 468 29 L 225 69 L 190 68 L 16 54 Z"
)
_PLATE = "M 13 69 L 72 61 L 200 74 L 244 66 L 294 68 L 210 93 L 17 76 Z"
_SHELL = (
    "M 193 93 L 365 42 L 464 30 L 460 41 L 469 54 L 463 66 "
    "L 468 78 L 463 92 L 469 108 L 462 128 L 469 141 L 463 155 "
    "L 468 169 L 465 181 Q 393 210 290 253 Q 269 263 251 262 Z"
)
_LIP = (
    "M 19 77 Q 22 73 34 75 L 198 91 Q 218 93 226 113 L 273 239 "
    "Q 280 264 252 262 L 105 248 Q 90 247 84 234 L 18 93 "
    "Q 14 83 19 77 Z"
)
_MOUTH = (
    "M 31 91 Q 31 87 38 88 L 195 104 Q 208 105 213 117 L 257 236 "
    "Q 261 249 249 248 L 107 235 Q 98 234 94 224 Z"
)


def stage1(p):
    # Wing glove, boundary-layer channel, and the splitter at its lower edge.
    _areas(p, "ink", "M 17 52 L 209 60 L 465 24 L 464 44 L 209 100 L 24 78 Z")
    _areas(p, "light", _ROOT, _PLATE)
    _areas(
        p,
        "steel",
        "M 12 49 Q 158 36 263 35 L 463 19 L 468 29 L 225 69 L 190 68 Z",
        "M 25 68 L 71 62 L 200 74 L 242 68 L 201 83 Z",
    )
    _areas(p, "mid", "M 18 53 L 205 58 L 363 41 L 225 69 L 190 68 Z")
    _areas(
        p,
        "paper",
        "M 15 48 Q 160 20 253 20 L 410 10 L 344 20 L 163 31 Z",
        "M 14 69 L 197 82 L 216 80 L 200 87 L 16 73 Z",
    )
    _lines(p, "ink", 2, _ROOT, _PLATE)

    # Side casing, with broad facets and the lower return into the duct floor.
    _areas(p, "light", _SHELL)
    _areas(
        p,
        "steel",
        "M 198 93 L 365 42 L 464 30 L 460 41 L 469 54 L 464 63 "
        "L 394 75 L 373 89 L 289 106 L 228 131 Z",
        "M 243 164 L 321 153 L 378 149 L 428 133 L 465 136 L 469 141 "
        "L 463 155 L 468 169 L 465 181 L 273 256 Z",
    )
    _areas(
        p,
        "mid",
        "M 268 221 Q 338 202 409 184 L 466 165 L 468 169 L 465 181 "
        "Q 391 211 290 253 Q 269 263 251 262 Z",
        "M 213 97 L 235 91 Q 243 97 251 116 L 300 249 L 265 259 Z",
    )
    _areas(
        p,
        "paper",
        "M 221 101 Q 289 76 395 56 L 463 46 L 401 59 L 269 90 Z",
        "M 262 120 L 371 91 L 464 75 L 406 90 L 365 97 Z",
        "M 257 189 Q 347 168 418 151 L 377 165 Z",
    )
    _areas(p, "ice", "M 230 106 L 264 94 L 338 77 L 249 102 Z")
    _lines(p, "ink", 2, "M 202 93 Q 318 47 465 30", "M 465 181 Q 393 210 290 253 Q 269 263 251 262")
    _lines(
        p,
        "ink",
        1,
        "M 464 30 L 460 41 L 469 54 L 463 66 L 468 78 L 463 92 "
        "L 469 108 L 462 128 L 469 141 L 463 155 L 468 169 L 465 181",
    )

    # Bright bevel around the opening and dark interior.
    _areas(p, "light", _LIP)
    _areas(
        p,
        "mid",
        "M 18 87 L 26 90 L 96 231 Q 101 238 113 239 L 259 253 "
        "L 269 247 Q 266 261 251 259 L 104 245 Q 92 245 85 232 Z",
    )
    _areas(
        p,
        "paper",
        "M 18 83 Q 17 73 34 75 L 198 91 Q 218 93 226 113 L 273 239 "
        "Q 280 264 252 262 L 105 248 Q 92 247 87 236 Q 94 242 106 243 "
        "L 251 256 Q 272 257 266 239 L 219 115 Q 214 99 196 98 Z",
    )
    _areas(p, "ink", _MOUTH)
    _areas(
        p,
        "mid",
        "M 33 91 L 58 104 L 80 130 L 126 208 L 102 224 Z",
        "M 38 88 L 195 104 Q 208 105 213 117 L 224 146 L 93 134 L 51 115 Z",
    )
    _areas(
        p,
        "steel",
        "M 38 90 L 193 106 L 209 113 L 213 125 L 59 110 Z",
        "M 43 107 L 71 128 L 109 201 L 100 215 Z",
        "M 95 222 L 126 208 L 247 214 L 255 233 L 116 224 Z",
    )
    _areas(
        p,
        "light",
        "M 96 224 L 110 220 L 254 233 L 256 240 L 103 227 Z",
        "M 38 91 L 52 97 L 56 111 L 78 131 L 62 123 Z",
    )
    _lines(p, "ink", 3, _LIP)
    _lines(
        p, "ink", 2, _MOUTH, "M 37 92 L 63 114 L 105 138 L 222 149", "M 96 224 L 126 208 L 247 214"
    )


def stage2(p):
    # Structural seams and pale backing edges along the wing fillet.
    _lines(p, "paper", 1, "M 28 49 L 198 63 L 346 45", "M 200 28 Q 306 26 431 14 M 251 54 L 423 29")
    _lines(
        p,
        "ink",
        1,
        "M 15 48 L 195 61 Q 275 54 405 34 L 467 26",
        "M 78 38 L 144 45 L 193 60 M 172 24 L 213 35 L 254 53",
        "M 289 16 L 318 26 L 335 43 M 395 10 L 416 22 L 420 32",
        "M 228 40 L 295 34 L 303 40 L 236 48 Z",
        "M 25 68 L 189 82 L 202 81 L 228 74",
        "M 51 64 L 66 72 M 124 67 L 141 78 M 180 73 L 190 82",
    )
    _lines(p, "light", 1, "M 233 66 L 332 50 M 279 61 L 286 64")
    for x in (46, 94, 162):
        y = 54 + int(0.08 * (x - 16))
        p.line([(x, y + 2), (x + 4, y + 6)], "mid", 2)

    # Inside the lip, the ramp is broken into overlapping slats.
    _lines(
        p,
        "ink",
        1,
        "M 22 86 Q 21 80 34 82 L 197 98 Q 211 99 219 116 L 266 240 "
        "Q 272 257 251 256 L 104 243 Q 92 242 88 231 L 22 86",
        "M 39 95 L 204 111 M 59 112 L 215 127 M 76 123 L 218 136",
        "M 77 106 L 83 115 M 135 111 L 141 120 M 186 116 L 190 125",
        "M 54 124 L 83 144 L 119 210 M 67 153 L 102 180",
        "M 109 219 L 253 232 M 117 215 L 250 226 M 127 211 L 247 219",
    )
    _lines(
        p,
        "paper",
        1,
        "M 47 99 L 204 115 M 66 116 L 214 130 M 85 127 L 216 139",
        "M 28 97 L 92 231 Q 96 239 108 239 L 249 252",
        "M 102 225 L 214 235 M 56 132 L 88 198",
        "M 127 213 L 186 217 M 214 219 L 245 222",
    )
    _lines(
        p,
        "ice",
        1,
        "M 54 105 L 136 113 M 157 115 L 207 120",
        "M 116 144 L 211 152 M 127 203 L 242 209",
        "M 222 129 L 259 230 Q 266 246 257 249",
    )
    _lines(
        p,
        "mid",
        1,
        "M 117 151 L 208 159 M 131 158 L 187 163",
        "M 134 197 L 231 202 M 137 150 L 119 136",
        "M 228 162 L 240 193 M 131 215 L 143 211",
    )
    _lines(p, "steel", 1, "M 85 135 L 122 197 M 90 140 L 117 186 M 111 165 L 126 192")
    for x in range(51, 193, 23):
        y = 85 + round(0.098 * (x - 51))
        p.line([(x, y), (x + 1, y)], "ink", 1)
    for x in range(114, 246, 22):
        y = 244 + round(0.09 * (x - 114))
        p.line([(x, y), (x + 1, y)], "ink", 1)

    # External access covers, the louvred panel and its adjacent fairing.
    _lines(
        p,
        "ink",
        1,
        "M 219 87 Q 232 95 238 113 L 289 253",
        "M 236 81 Q 246 92 252 109 L 303 247",
        "M 318 58 L 330 76 L 380 216",
        "M 244 96 Q 311 74 387 59 L 463 45",
        "M 248 103 L 331 80 L 375 194 L 291 222",
        "M 262 141 L 269 138 M 282 199 L 365 175",
        "M 269 177 L 279 175 M 291 239 L 382 208 L 466 175",
        "M 362 50 L 382 72 L 424 198 M 403 41 L 423 64 L 468 167",
        "M 337 91 L 461 64 M 366 176 L 467 146",
        "M 345 89 L 373 83 L 393 138 L 365 146 Z",
        "M 391 79 L 419 73 L 440 126 L 411 134 Z",
        "M 436 72 L 465 66 M 454 118 L 465 115",
        "M 374 168 L 397 161 L 401 173 L 378 181 Z",
        "M 415 161 L 447 151 L 452 163 L 419 174 Z",
    )
    _lines(
        p,
        "mid",
        1,
        "M 351 96 L 370 92 L 384 130 L 366 136 Z",
        "M 397 86 L 416 81 L 432 120 L 412 126 Z",
        "M 443 81 L 458 78 L 464 94 L 449 98 Z",
    )
    _lines(
        p,
        "paper",
        1,
        "M 235 119 L 282 248 M 253 110 L 292 216",
        "M 293 225 L 371 199 M 377 178 L 396 172",
        "M 422 170 L 449 162 M 396 139 L 451 125",
        "M 372 84 L 390 134 M 420 75 L 435 115",
    )
    p.path("M 260 122 L 331 103 L 356 168 L 285 190 Z", w=2, fill="mid")
    p.path("M 264 125 L 330 107 L 351 166 L 286 185 Z", w=1, fill="ink")
    for i in range(8):
        x = 265 + 8 * i
        y = 126 - round(2.2 * i)
        p.poly([(x, y), (x + 5, y - 1), (x + 26, y + 55), (x + 21, y + 57)], c=None, fill="light")
        p.line([(x + 1, y), (x + 22, y + 55)], "paper", 1)
        p.line([(x + 5, y), (x + 25, y + 54)], "steel", 1)
    _lines(p, "paper", 1, "M 261 120 L 331 101 M 286 192 L 356 170")
    for x, y in [
        (351, 92),
        (370, 87),
        (368, 141),
        (388, 136),
        (397, 82),
        (416, 77),
        (414, 129),
        (435, 124),
        (438, 55),
        (291, 205),
        (351, 187),
        (313, 87),
        (455, 107),
    ]:
        p.oval(x, y, 1.4, 1.4, w=1)
    # One small red service arrow and a leader to the actual splitter edge.
    p.poly(
        [(266, 111), (281, 101), (280, 105), (304, 99), (305, 102), (282, 108), (284, 111)],
        c="red",
        w=1,
        fill="red",
    )
    p.text(11, 5, "附面层隔板", 19)
    p.line([(11, 28), (113, 28), (156, 76)], "blue", 1)
    p.oval(156, 76, 3, 3, c="blue", w=1, fill="blue")
