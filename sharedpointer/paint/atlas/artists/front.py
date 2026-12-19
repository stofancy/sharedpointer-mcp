"""Head-on view in flight. Distances on the two sides share the same datum."""

from sharedpointer.paint.geometry import curves

CX = 367
STATIONS = ((155, 212, 11), (205, 216, 9), (266, 220, 7))


class Side:
    def __init__(self, p, sign):
        self.p = p
        self.sign = sign

    def point(self, d, y):
        return CX + self.sign * d, y

    def path(self, s, c="ink", w=1, fill=None):
        self.p.shape([[self.point(*pt) for pt in seg] for seg in curves(s)], c, w, fill)

    def line(self, *pts, c="ink", w=1):
        self.p.line([self.point(*pt) for pt in pts], c, w)

    def poly(self, *pts, c="ink", w=1, fill=None):
        self.p.poly([self.point(*pt) for pt in pts], c, w, fill)


def _tail(s):
    # Fin roots disappear behind the stabilators and leading edge extensions.
    s.path(
        "M 87 192 Q 100 165 102 137 L 109 74 L 111 66 L 118 66 "
        "L 120 72 L 117 148 L 117 172 L 122 193 Z",
        w=3,
        fill="paper",
    )
    s.path(
        "M 114 68 L 118 73 L 115 151 L 118 187 L 96 187 Q 102 165 105 142 Z", c=None, fill="light"
    )
    s.path("M 117 78 L 115 157 L 117 183 L 106 183 L 111 157 Z", c=None, fill="steel")
    s.path("M 111 79 L 112 69 L 117 69 L 118 79 Z", c=None, fill="mid")
    s.path(
        "M 87 189 Q 111 177 146 183 L 213 194 L 218 197 L 216 199 L 148 195 L 118 197 L 93 205 Z",
        w=2,
        fill="paper",
    )
    s.path(
        "M 94 195 Q 115 184 148 188 L 212 197 L 150 193 L 115 196 L 94 203 Z", c=None, fill="light"
    )
    s.path("M 86 251 L 104 237 L 113 276 L 126 317 L 120 319 L 96 282 Z", w=3, fill="light")
    s.path("M 100 255 L 107 266 L 123 316 L 118 311 L 105 282 Z", c=None, fill="steel")


def _wing(s):
    # Tapered outer panels, empty launch rails and three foreshortened pylons.
    s.path(
        "M 23 162 Q 53 181 98 186 L 155 194 L 354 220 "
        "L 354 226 L 216 216 L 155 212 Q 122 211 106 234 "
        "L 70 244 L 28 228 Z",
        w=3,
        fill="paper",
    )
    s.path(
        "M 30 177 Q 79 192 134 198 L 351 223 L 216 214 L 154 210 "
        "Q 123 208 103 232 L 79 240 L 40 223 Z",
        c=None,
        fill="light",
    )
    s.path(
        "M 96 201 Q 128 208 163 208 L 241 215 L 157 210 Q 123 208 103 231 Z", c=None, fill="steel"
    )
    s.poly(
        (348, 219),
        (359, 219),
        (362, 221),
        (362, 225),
        (359, 227),
        (348, 227),
        (346, 225),
        (346, 221),
        w=2,
        fill="light",
    )
    for d, y, h in STATIONS:
        s.poly(
            (d - 4, y - 1),
            (d + 4, y),
            (d + 3, y + h - 1),
            (d - 2, y + h),
            (d - 4, y + h - 2),
            w=2,
            fill="light",
        )


def _intake(s):
    # A narrow splitter gap above a deep, oblique rectangular duct.
    s.path(
        "M 27 205 L 51 199 L 96 203 L 104 213 L 110 231 "
        "L 105 269 L 99 280 L 50 276 L 39 269 L 32 251 Z",
        w=3,
        fill="light",
    )
    s.path(
        "M 31 210 L 47 201 L 95 205 L 104 218 L 69 215 L 44 214 L 36 239 Z", c=None, fill="steel"
    )
    s.path("M 48 204 L 93 207 L 101 213 L 46 209 Z", w=1, fill="ink")
    s.path(
        "M 41 218 L 46 209 L 98 213 L 105 222 L 101 261 L 96 272 L 51 269 L 45 264 Z",
        w=2,
        fill="paper",
    )
    s.path("M 45 219 L 49 213 L 95 217 L 101 223 L 97 261 L 94 268 L 52 265 Z", w=2, fill="mid")
    s.path("M 47 220 L 97 225 L 94 258 L 55 255 Z", c=None, fill="ink")
    s.path("M 48 219 L 50 214 L 94 218 L 98 224 Z", c=None, fill="steel")
    s.path("M 54 257 L 94 260 L 95 265 L 52 263 Z", c=None, fill="steel")
    s.path(
        "M 38 243 L 46 262 L 51 270 L 95 274 L 101 269 L 98 278 L 51 274 L 41 268 Z",
        c=None,
        fill="mid",
    )


def _fuselage(p):
    p.path(
        "M 305 198 Q 322 184 335 159 Q 367 139 399 159 "
        "Q 412 184 429 198 L 411 207 L 405 252 L 392 265 "
        "Q 367 274 342 265 L 329 252 L 323 207 Z",
        w=2,
        fill="light",
    )
    p.path(
        "M 327 208 Q 367 181 407 208 L 403 251 L 391 263 Q 367 272 343 263 L 331 251 Z",
        c=None,
        fill="steel",
    )
    # The windscreen wraps around the headrest and the forward instrument hood.
    p.path(
        "M 332 176 C 334 142 347 128 367 128 C 387 128 400 142 402 176 L 396 188 L 338 188 Z",
        w=3,
        fill="steel",
    )
    p.path("M 336 170 Q 340 130 367 130 Q 394 130 398 170 Q 367 156 336 170 Z", c=None, fill="ice")
    p.path(
        "M 340 175 Q 343 165 352 161 L 353 150 Q 367 143 381 150 L 382 161 Q 391 165 394 175 Z",
        w=2,
        fill="mid",
    )
    p.path("M 356 167 L 356 153 Q 367 147 378 153 L 378 167 L 374 171 L 360 171 Z", w=1, fill="ink")
    p.path("M 334 177 Q 367 160 400 177 L 408 196 L 326 196 Z", w=2, fill="light")
    p.path("M 339 177 Q 367 165 395 177 L 383 183 L 351 183 Z", c=None, fill="paper")
    # Infrared search and track fairing sits on aircraft starboard.
    p.path("M 327 186 Q 325 171 336 169 Q 347 169 348 183 L 339 190 Z", w=2, fill="mid")
    p.oval(337, 178, 6, 6, w=1, fill="ink")
    # Smooth ogive in end projection, with a broad upper highlight.
    p.path(
        "M 367 178 C 342 178 325 195 325 220 "
        "C 325 244 343 262 367 262 C 391 262 409 244 409 220 "
        "C 409 195 392 178 367 178 Z",
        w=3,
        fill="light",
    )
    p.path(
        "M 328 218 C 329 195 348 181 367 181 Q 386 181 399 197 Q 358 179 328 218 Z",
        c=None,
        fill="paper",
    )
    p.path("M 329 230 Q 365 260 405 227 Q 398 259 367 260 Q 337 258 329 230 Z", c=None, fill="mid")
    p.path(
        "M 337 244 Q 367 264 397 244 Q 384 260 367 260 Q 350 260 337 244 Z", c=None, fill="steel"
    )


def stage1(p):
    for sign in (-1, 1):
        s = Side(p, sign)
        _tail(s)
        _wing(s)
        _intake(s)
    _fuselage(p)


def _tail_detail(s):
    s.line((110, 80), (118, 80))
    s.line((111, 90), (107, 134), (103, 160), (98, 177))
    s.line((106, 132), (116, 133))
    s.line((101, 161), (115, 162))
    s.line((113, 88), (110, 126), (108, 158), (106, 177), c="mid")
    s.line((111, 94), (116, 94), (115, 110), (111, 110), c="mid")
    s.line((105, 143), (112, 144), (112, 153), (104, 152), c="mid")
    s.line((116, 84), (114, 148), (115, 172), c="paper")
    s.line((112, 69), (116, 69), c="ice", w=2)
    s.line((110, 82), (117, 82), c="red", w=2)
    s.path("M 109 190 Q 125 183 157 188 L 202 196")
    s.line((136, 183), (138, 191), c="mid")
    s.line((168, 188), (170, 194), c="mid")
    s.line((104, 276), (120, 315))
    s.line((112, 302), (119, 301), c="mid")
    s.line((109, 274), (118, 305), c="paper")


def _wing_detail(s):
    s.path("M 61 189 Q 92 198 146 201 L 260 215 L 345 223")
    s.path("M 66 184 Q 94 194 172 200 L 270 212", c="light")
    s.path("M 113 205 Q 134 203 168 206 L 232 213", c="mid")
    s.path("M 106 216 Q 121 207 140 208", c="paper")
    for x, y, k in (
        (118, 190, 17),
        (150, 195, 16),
        (192, 200, 13),
        (215, 203, 12),
        (262, 209, 10),
        (306, 215, 7),
        (336, 219, 6),
    ):
        s.line((x, y), (x + 3, y + k))
    for d, y, h in STATIONS:
        s.line((d - 2, y + 1), (d - 1, y + h - 3), (d + 2, y + h - 3))
        s.line((d + 2, y + 2), (d + 2, y + h - 4), c="paper")
    s.line((350, 220), (350, 226))
    s.line((353, 222), (358, 222), c="blue" if s.sign < 0 else "red", w=2)
    s.line((82, 191), (86, 197), (97, 199), (101, 195), c="mid")
    s.line((65, 193), (76, 195), (78, 199), (58, 197))
    s.line((72, 189), (84, 192), c="paper")
    s.line((110, 199), (114, 205), (125, 206), c="mid")


def _duct_detail(s):
    s.line((46, 203), (67, 203), (94, 206), c="paper")
    s.line((53, 212), (82, 214), (96, 216), c="mid")
    s.line((47, 219), (98, 224))
    s.line((49, 221), (96, 226), c="light")
    s.line((51, 225), (95, 229), c="mid")
    s.line((52, 229), (95, 233), c="mid")
    s.line((55, 252), (94, 255), c="mid")
    s.line((54, 258), (95, 261))
    s.line((55, 264), (93, 267), c="light")
    s.line((51, 272), (95, 275), (99, 272), c="paper")
    s.line((43, 238), (48, 258), (53, 268), c="mid")
    s.line((109, 230), (106, 236), (103, 260), (98, 270), c="steel")
    s.line((104, 220), (101, 253), (98, 262), c="mid")
    s.line((102, 217), (105, 224), (103, 238), c="paper")
    s.line((96, 269), (98, 275))
    s.line((48, 267), (44, 269))
    s.line((47, 245), (48, 252), (52, 258), c="light")
    for d in (55, 66, 77, 88):
        y = 215 + (d - 55) // 11
        s.line((d, y), (d + 2, y + 3), c="light")
    s.line((36, 237), (41, 256), (46, 264), c="light")
    s.line((41, 252), (41, 261), (46, 267))


def _nose_detail(p):
    for sign in (-1, 1):
        s = Side(p, sign)
        s.path("M 31 169 Q 28 140 8 134")
        s.path("M 24 167 Q 27 142 9 135", c="paper", w=2)
        s.line((14, 151), (16, 163), (22, 170))
        s.line((11, 157), (10, 164), (6, 167), c="light")
        s.line((18, 164), (24, 168), c="steel")
        s.line((40, 184), (47, 190), (45, 196), c="mid")
        s.line((41, 195), (48, 199), (54, 197))
        s.line((49, 188), (54, 192), c="mid")
        s.line((52, 188), (57, 192), c="mid")
        s.line((55, 188), (60, 192), c="mid")
        s.line((36, 251), (26, 262), (19, 264))
    p.path("M 347 145 Q 355 132 369 132 Q 377 132 383 136", c="paper", w=2)
    p.path("M 352 147 Q 367 140 382 147", w=1)
    p.path("M 358 155 Q 367 150 376 155", c="ice", w=2)
    p.line([(362, 158), (372, 158)], c="steel", w=1)
    p.path("M 348 176 Q 367 168 386 176", w=1)
    p.oval(337, 178, 4, 4, c="steel", w=1)
    p.oval(335, 176, 2, 2, c="ice", w=1, fill="ice")
    p.line([(335, 175), (336, 175)], c="paper", w=1)
    p.path("M 330 219 C 333 199 351 186 375 187", c="mid", w=1)
    p.path("M 344 203 Q 352 196 365 195", c="paper", w=1)
    p.path("M 403 209 Q 409 233 388 249", c="mid", w=1)
    p.path("M 339 238 Q 367 253 395 238", c="mid", w=1)
    p.path("M 331 224 Q 333 232 338 236", c="mid", w=1)
    p.line([(363, 265), (371, 265)], w=2)


def _labels(p):
    p.text(367, 22, "风挡", 20, align="center")
    p.text(520, 329, "进气口", 20, align="center")
    p.line([(333, 47), (401, 47), (401, 120), (380, 141)], c="blue", w=2)
    p.line([(439, 245), (439, 314), (479, 354), (561, 354)], c="blue", w=2)
    for x, y in ((380, 141), (439, 245)):
        p.oval(x, y, 4, 4, c="blue", w=1, fill="blue")


def stage2(p):
    for sign in (-1, 1):
        s = Side(p, sign)
        _tail_detail(s)
        _wing_detail(s)
        _duct_detail(s)
    _nose_detail(p)
    _labels(p)
