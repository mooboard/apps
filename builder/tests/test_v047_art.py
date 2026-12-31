"""The 0.4.7 art pass: shapes that sat crooked, text that ran into text, and stills that showed the wrong moment.
The icon and still tests need Pillow only. The app tests run in the dev kit's native runtime and skip without it,
as test_v045_roadmap.py does."""
import json
import os
from pathlib import Path
import sys
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_v045_roadmap as roadmap  # noqa: E402

HAVE = roadmap.HAVE
if HAVE:
    host = roadmap.host
need = unittest.skipUnless(HAVE, "needs the dev kit's native runtime")

FANTASY, CASSETTE = "Lifestyle/Fantasy Football", "Ambiance/Vintage Cassette Deck"
STOCKS, SKETCH, BLOCKS = "Tools/Stocks", "Tools/Pixel Sketch", "Games/Falling Blocks"
GITHUB, YOUTUBE, TIDE = "Tools/GitHub Counter", "Tools/YouTube Subscribers", "Lifestyle/Tide Watch"
VFD = "Ambiance/HiFi VFD Spectrum"
TALLY, INTERVALS, JOKE, TARGET = ("Tools/Tally Counter", "Tools/Intervals", "Lifestyle/Daily Bits",   # the joke face moved here
                                  "Games/Target Practice")
VERSIONS = {FANTASY: "1.0.1", CASSETTE: "1.0.1", STOCKS: "1.0.1", SKETCH: "1.0.1", BLOCKS: "1.2.0",
            GITHUB: "1.0.1", YOUTUBE: "1.1.0", TALLY: "1.0.1", INTERVALS: "1.0.1", TARGET: "1.3.0",
            "Ambiance/Bonsai Life": "1.1.0", "Ambiance/Fireplace": "1.0.1", "Games/Game of Life": "1.0.1",
            "Games/Snake": "1.2.0", "Lifestyle/Habit Streaks": "1.0.1",
            "Lifestyle/OK to Wake": "1.0.1", "Lifestyle/Pooja": "2.1.1", "Tools/Scoreboard": "1.0.1",
            "Tools/Transit": "1.3.0", "Tools/Countdowns": "1.0.1", "Tools/Dice": "1.0.1", "Games/Minesweeper": "1.3.0"}   # the four games moved on with difficulty
ROUND = [0, 4, 8, 8, 10, 10, 10, 10, 8, 8, 4, 0]     # a 10 wide pixel circle, row by row
NOT_MINE = ("Nudges", "Water Reminder", "Sit Stand")
BLACK = (0, 0, 0)
BASE = 1795100000


def led(folder):
    """the app's LED icon as frames of 12 rows of 12 colors"""
    strip = Image.open(ROOT / folder / "listing" / "icon-led.png").convert("RGB")
    return [[[strip.getpixel((x, f * 12 + y)) for x in range(12)] for y in range(12)]
            for f in range(strip.size[1] // 12)]


def icon(folder):
    img = Image.open(ROOT / folder / "icon.png").convert("RGB")
    return [[img.getpixel((x, y)) for x in range(32)] for y in range(32)]


def twice(frame):
    """a 12 x 12 frame as the 32 x 32 store icon shows it"""
    return [[frame[(y - 4) // 2][(x - 4) // 2] if 4 <= x < 28 and 4 <= y < 28 else BLACK for x in range(32)]
            for y in range(32)]


def shot(folder, n):
    """a still as 32 rows of 128 colors, read at each dot's middle"""
    img = Image.open(ROOT / folder / "listing" / ("shot-%d.png" % n)).convert("RGB")
    return [[img.getpixel((x * 8 + 4, y * 8 + 4)) for x in range(128)] for y in range(32)]


class Versions(unittest.TestCase):
    def test_every_changed_app_has_a_new_version(self):
        for folder, version in VERSIONS.items():
            man = json.loads((ROOT / folder / "mooboard.json").read_text(encoding="utf-8"))
            number = lambda v: tuple(int(n) for n in v.split("."))
            self.assertGreaterEqual(number(man["version"]), number(version), folder)


def mirrored(frame):
    return all([p != BLACK for p in row] == [p != BLACK for p in row][::-1] for row in frame)


class Pulled(unittest.TestCase):
    def test_tide_watch_is_out_of_the_store(self):
        self.assertFalse((ROOT / TIDE).exists())
        listings = json.loads((ROOT / "listings.json").read_text(encoding="utf-8"))
        self.assertNotIn("tide-watch", listings["apps"])

    def test_focus_is_out_of_the_store(self):
        self.assertFalse((ROOT / "Tools/Focus").exists())
        listings = json.loads((ROOT / "listings.json").read_text(encoding="utf-8"))
        self.assertNotIn("focus", listings["apps"])

    def test_hifi_vfd_spectrum_is_out_of_the_store(self):
        self.assertFalse((ROOT / VFD).exists())
        listings = json.loads((ROOT / "listings.json").read_text(encoding="utf-8"))
        self.assertNotIn("vfd-stereo", listings["apps"])


class Icons(unittest.TestCase):
    def test_the_sketched_heart_is_the_same_on_both_sides(self):
        frames = led(SKETCH)
        for n in (0, 1, 2, 3, 15):
            self.assertTrue(mirrored(frames[n]), n)
        widths = [sum(1 for p in row if p != BLACK) for row in frames[0]]
        self.assertEqual(widths, [0, 0, 6, 10, 10, 10, 8, 6, 4, 2, 0, 0])

    def test_the_github_star_has_five_even_points(self):
        gold = (255, 200, 40)
        for n, frame in enumerate(led(GITHUB)):
            star = [[p == gold for p in row] for row in frame]
            self.assertTrue(all(row == row[::-1] for row in star), n)
            widths = [sum(row) for row in star]
            self.assertEqual(widths, [2, 2, 4, 12, 10, 8, 6, 8, 6, 6, 4, 0], n)
        self.assertEqual(icon(GITHUB), twice(led(GITHUB)[0]))

    def test_the_youtube_mark_is_a_red_button_with_a_white_triangle(self):
        first = led(YOUTUBE)[0]
        white = [[x for x in range(12) if min(first[y][x]) > 200] for y in range(12)]
        self.assertEqual(white[3:9], [[5], [5, 6], [5, 6, 7], [5, 6, 7], [5, 6], [5]])
        red = [sum(1 for p in row if p[0] > 180 and p[1] < 60) for row in first]
        self.assertEqual(red, [0, 0, 8, 9, 8, 7, 7, 8, 9, 8, 0, 0])
        self.assertEqual(icon(YOUTUBE), twice(first))

    def test_the_football_starts_with_its_laces_across_the_middle(self):
        lace = (230, 230, 230)
        first = led(FANTASY)[0]
        rows = [y for y, row in enumerate(first) if lace in row]
        self.assertEqual(rows, [4, 5, 6])
        self.assertEqual(icon(FANTASY), twice(first))

    def test_the_stocks_line_draws_on_and_ends_in_a_square_arrow(self):
        green = (52, 199, 89)
        frames = led(STOCKS)
        self.assertEqual(len(frames), 16)
        lit = [{(x, y) for y, row in enumerate(f) for x, p in enumerate(row) if p == green} for f in frames]
        self.assertEqual(lit[1], set())
        for n in range(2, 16):
            self.assertTrue(lit[n - 1] <= lit[n], n)
        self.assertEqual(lit[0], lit[15])
        top, right = min(y for _, y in lit[0]), max(x for x, _ in lit[0])
        self.assertIn((right, top), lit[0])
        self.assertEqual(sum(1 for x, y in lit[0] if y == top), 4)
        self.assertEqual(sum(1 for x, y in lit[0] if x == right), 4)
        self.assertEqual(icon(STOCKS), twice(frames[0]))

    def test_pixel_sketch_starts_with_its_drawing(self):
        frames = led(SKETCH)
        lit = lambda frame: sum(1 for row in frame for p in row if p != BLACK)
        self.assertEqual(lit(frames[0]), max(lit(f) for f in frames))
        self.assertEqual(lit(frames[4]), 0)
        self.assertEqual(len(frames), 16)


def margins(rows):
    lit = [(x, y) for y, row in enumerate(rows) for x, p in enumerate(row) if p != BLACK]
    xs, ys = [x for x, _ in lit], [y for _, y in lit]
    return min(xs), len(rows[0]) - 1 - max(xs), min(ys), len(rows) - 1 - max(ys)


def spans(frame, wanted=lambda p: p != BLACK):
    """how wide each row's art is, from its first lit dot to its last"""
    out = []
    for row in frame:
        xs = [x for x, p in enumerate(row) if wanted(p)]
        out.append(max(xs) - min(xs) + 1 if xs else 0)
    return out


class Centered(unittest.TestCase):
    def test_every_drawn_store_icon_sits_within_half_a_pixel(self):
        for path in sorted(ROOT.glob("*/*/icon.png")):
            folder = str(path.parent.relative_to(ROOT))
            if path.parent.name in NOT_MINE or path.parent.name == "Make a Face":   # its icon is cut from the face
                continue
            rows = icon(folder)
            if (path.parent / "listing" / "icon-led.png").exists() and rows == twice(led(folder)[0]):
                continue   # the LED frame at 2x
            left, right, top, bottom = margins(rows)
            if (left, right) != (0, 0):
                self.assertLessEqual(abs(left - right), 1, folder)
            if bottom != 0:   # a scene stands on the bottom edge
                self.assertLessEqual(abs(top - bottom), 1, folder)

    def test_tally_counters_number_sits_in_the_middle(self):
        for n, frame in enumerate(led(TALLY)):
            left, right, top, bottom = margins(frame)
            self.assertEqual((top, bottom), (3, 2), n)
            self.assertLessEqual(abs(left - right), 1, n)
        left, right, top, bottom = margins(icon(TALLY))
        self.assertLessEqual(abs(top - bottom), 1)


    def test_the_countdowns_number_sits_in_the_middle_of_the_page(self):
        blue, white = (60, 170, 255), (255, 255, 255)
        for n, frame in enumerate(led("Tools/Countdowns")):
            self.assertEqual([[p == blue for p in frame[y]] for y in (1, 2)], [[0 < x < 11 for x in range(12)]] * 2, n)
            for y in (3, 9):
                self.assertEqual([x for x in range(12) if frame[y][x] != BLACK], [1, 10], (n, y))
            digit = [(x, y) for y in range(3, 10) for x in range(2, 10) if frame[y][x] == blue]
            self.assertEqual((min(y for _, y in digit), max(y for _, y in digit)), (4, 8), n)
            left, right = min(x for x, _ in digit) - 2, 9 - max(x for x, _ in digit)
            self.assertLessEqual(abs(left - right), 1, n)
            self.assertEqual([frame[10][x] == white for x in range(12)], [0 < x < 11 for x in range(12)], n)


class MinesweeperTiles(unittest.TestCase):
    def test_four_even_tiles_fill_the_icon_with_one_gap(self):
        frames = led("Games/Minesweeper")
        self.assertEqual(len(frames), 15)
        for n, frame in enumerate(frames):
            for y in range(12):
                for x in range(12):
                    gap = x in (5, 6) or y in (5, 6)
                    self.assertEqual(frame[y][x] == BLACK, gap, (n, x, y))

    def test_it_rests_on_a_one_and_a_flag(self):
        first = led("Games/Minesweeper")[0]
        blue = [(x, y) for y in range(5) for x in range(5) if first[y][x] == (60, 170, 255)]
        self.assertEqual(blue, [(2, 0), (1, 1), (2, 1), (2, 2), (2, 3), (1, 4), (2, 4), (3, 4)])
        red = [(x, y) for y in range(5) for x in range(7, 12) if first[y][x] == (255, 59, 48)]
        self.assertEqual(red, [(8, 0), (9, 0), (8, 1), (9, 1)])
        self.assertEqual(first, led("Games/Minesweeper")[14])


class DicePips(unittest.TestCase):
    def test_every_pip_is_two_by_two_on_one_grid(self):
        frames = led("Tools/Dice")
        self.assertEqual(len(frames), 18)
        for n, frame in enumerate(frames):
            face = n // 3 + 1
            self.assertEqual(margins(frame), (1, 1, 1, 1), n)
            self.assertTrue(mirrored(frame) or face in (2, 3), n)
            dark = {(x, y) for y in range(2, 10) for x in range(2, 10) if frame[y][x] == BLACK}
            pips = {(x, y) for x, y in dark if x % 3 == 2 and y % 3 == 2}
            self.assertEqual(len(pips), face, n)
            self.assertEqual(dark, {(x + dx, y + dy) for x, y in pips for dx in (0, 1) for dy in (0, 1)}, n)


class Circles(unittest.TestCase):
    def test_the_intervals_stopwatch_is_a_true_circle(self):
        cream = lambda p: p == (245, 233, 214)
        for n, frame in enumerate(led(INTERVALS)):
            ring = [[cream(p) for p in row] for row in frame]
            self.assertEqual(spans(frame, cream), ROUND, n)
            self.assertEqual(ring[1:11], [row[::-1] for row in ring[1:11]], n)
            self.assertEqual(ring[1:11], ring[1:11][::-1], n)
            self.assertEqual([x for x in range(12) if frame[0][x] != BLACK], [5, 6], n)

    def test_the_intervals_wedge_stays_inside_the_ring_and_grows(self):
        frames = led(INTERVALS)
        self.assertEqual(len(frames), 16)
        red = [sum(1 for row in f for p in row if p == (255, 59, 48)) for f in frames]
        green = [sum(1 for row in f for p in row if p == (52, 199, 89)) for f in frames]
        self.assertEqual(red[0], 0)
        self.assertEqual(red[1:10], sorted(red[1:10]))
        self.assertEqual(green[11:], sorted(green[11:]))
        self.assertEqual(red[9], green[15])
        self.assertEqual(red[9], 52)

    def test_the_joke_face_is_a_true_circle_edge_to_edge(self):
        for n, frame in enumerate(led(JOKE)[:8]):
            self.assertEqual(spans(frame), [4, 8, 10, 10, 12, 12, 12, 12, 10, 10, 8, 4], n)
            self.assertTrue(mirrored(frame), n)
            self.assertEqual(margins(frame), (0, 0, 0, 0), n)

    def test_the_laughing_face_keeps_its_grin_and_tongue_in_the_middle(self):
        laugh = led(JOKE)[4]
        self.assertEqual([x for x in range(12) if laugh[5][x] == (255, 255, 255)], list(range(2, 10)))
        self.assertEqual([x for x in range(12) if laugh[7][x] == (255, 59, 48)], [5, 6])

    def test_the_target_sight_is_even_all_round(self):
        for n, frame in enumerate(led(TARGET)):
            mask = [[p != BLACK for p in row] for row in frame]
            self.assertEqual(mask, [row[::-1] for row in mask], n)
            self.assertEqual(mask, mask[::-1], n)
            ring = lambda p: p == (53, 197, 229)
            self.assertEqual(spans(frame, ring)[2:10], [8, 8, 10, 0, 0, 10, 8, 8], n)


class Stills(unittest.TestCase):
    def test_pixel_sketch_shows_no_faded_frame(self):
        for n in (1, 2):
            brightest = max(max(p) for row in shot(SKETCH, n) for p in row[48:])
            self.assertGreaterEqual(brightest, 200, n)

    def test_falling_blocks_shows_a_game_in_play(self):
        for n in (1, 2, 3):
            well = [row[52:76] for row in shot(BLOCKS, n)[4:16]]
            lit = sum(1 for row in well for p in row if max(p) > 60)
            self.assertLess(lit, 100, n)


@need
class FantasyLabel(unittest.TestCase):
    def rows_lit(self, rgb, ys):
        return [(x, y) for y in ys for x in range(76, 101) if host.at(rgb, x, y) != BLACK]

    def test_final_keeps_a_row_clear_of_both_scores(self):
        rgb = roadmap.frame(roadmap.ff_app(roadmap.sleeper(final=True)))
        self.assertEqual(self.rows_lit(rgb, (11, 18)), [])
        self.assertEqual({y for _, y in self.rows_lit(rgb, range(11, 19))}, set(range(12, 18)))

    def test_the_week_keeps_a_row_clear_of_both_scores(self):
        rgb = roadmap.frame(roadmap.ff_app(roadmap.sleeper(week=11)))
        self.assertEqual(self.rows_lit(rgb, (11, 18)), [])
        self.assertEqual({y for _, y in self.rows_lit(rgb, range(11, 19))}, set(range(12, 18)))


@need
class CassetteMeters(unittest.TestCase):
    def test_each_line_of_the_deck_has_a_clear_row_under_it(self):
        a = host.App(str(ROOT / CASSETTE))
        for ms in (0, 300, 700):
            rgb = a.rt.frame(host.ctx(ms=ms, epoch=BASE))
            for y in (8, 15, 22):
                lit = [x for x in range(68, 128) if host.at(rgb, x, y) != BLACK]
                self.assertEqual(lit, [], (ms, y))

    def test_the_side_and_the_tape_stay_inside_the_screen(self):
        a = host.App(str(ROOT / CASSETTE))
        rgb = a.rt.frame(host.ctx(ms=0, epoch=BASE))
        self.assertEqual([x for x in range(128) if host.at(rgb, x, 31) != BLACK], [])
        self.assertNotEqual([x for x in range(68, 128) if host.at(rgb, x, 29) != BLACK], [])


if __name__ == "__main__":
    unittest.main()
