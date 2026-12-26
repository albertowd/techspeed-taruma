"""The track's race video: a grid of karts racing from the afternoon into the night, filmed in Assetto Corsa with OBS in
4K HDR at 60 fps. What is the track's own (the race, the words, where the cameras stand) is in video/race.toml; this
script is the same in every track's repository.

    python tools/race_video.py            all the steps below, one after another
    python tools/race_video.py plan       works out the shots, and draws them on the lap (plan.png)
    python tools/race_video.py record     films them all in one race (takes/N.mp4), and makes a sheet of them (N.jpg)
    python tools/race_video.py compose    cuts the film together, by edit.toml
    python tools/race_video.py check      the film's length, loudness and repeated frames, and a sheet of it (film.jpg)

    --only late,night   record: only these shots, to film them again
    --trial             record: plays the shots without recording
    --preview           compose: a small, quick film

Everything goes to build/video/race. edit.toml there says which take of each shot is used and which part of it: record
puts the newest takes in, whole; change it after looking at the sheets, and compose again. The recordings are big (about
1.2 GB a minute): delete takes/ when the film is good.

It needs the Techspeed Kart repository beside this one (or KART_REPO: its tools drive OBS and the game), the track and
the kart installed in the game, Custom Shaders Patch, OBS open with its WebSocket server on and a scene showing the whole
4K HDR screen, and the packages in tools/requirements.txt. Leave the computer alone while it records (about 8 minutes).
OBS's profile, the game's race.ini and Custom Shaders Patch's settings are put back after.
"""
import argparse
import atexit
import configparser
import glob
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KART_REPO = os.environ.get("KART_REPO", os.path.join(os.path.dirname(ROOT), "techspeed-kart"))
if not os.path.isdir(KART_REPO):
    sys.exit("no %s: the race video needs the Techspeed Kart repository (or set KART_REPO)" % KART_REPO)
sys.path.insert(0, os.path.join(KART_REPO, "tools"))

import video_compose as vc  # noqa: E402  (the kart repository's)
import video_record as vr  # noqa: E402
import video_watch as vw  # noqa: E402

import kn5io  # noqa: E402

OUT = os.path.join(ROOT, "build", "video", "race")
TAKES = os.path.join(OUT, "takes")
PARTS = os.path.join(OUT, "parts")
PROGRAM = os.path.join(OUT, "program.json")
EDIT = os.path.join(OUT, "edit.toml")
APP = os.path.join(ROOT, "video", "ac_app", "race_video")
FONTS = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")
PAD = 0.6                  # s filmed before and after what may be used of a shot
FPS = 60
RECORD_KBPS = 160000       # the recording's bitrate; the film's: FILM_RATE (YouTube asks 66 to 85 Mbit/s for 4K 60 HDR)
FILM_RATE = ["-rc", "vbr", "-multipass", "fullres", "-b:v", "80M", "-maxrate", "120M", "-bufsize", "160M"]
OBS_PROFILE = "Race video (temporary)"
log = vr.log


def settings():
    with open(os.path.join(ROOT, "video", "race.toml"), "rb") as f:
        conf = tomllib.load(f)
    with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
        version = re.search(r"^## v?(\d\S*)", f.read(), re.M).group(1)
    words = dict(title=conf["film"]["title"], version=version, karts=conf["race"]["karts"])
    film = conf["film"]
    film["file"] = film["file"].format(**words)
    film["opening"], film["closing"] = ([line.format(**words) for line in film[k]] for k in ("opening", "closing"))
    return conf


# --- plan: the lap, and the shots on it -----------------------------------------------------------------------------

class Lap:
    """The layout's lap from the installed track (its AI line, x west and z north). at(s, side, up): the point s metres
    along the lap from the line, side metres left of the road's middle, up metres over the road."""

    def __init__(self, race):
        base = os.path.join(vr.AC_ROOT, "content", "tracks", race["track"])
        lay = race["layout"]
        with open(os.path.join(base, lay, "ai", "fast_lane.ai"), "rb") as f:
            b = f.read()
        n = struct.unpack_from("<i", b, 4)[0]
        rows = np.array([struct.unpack_from("<4f", b, 16 + i * 20) for i in range(n)])
        o = 16 + n * 20
        extra = np.frombuffer(b, "<f4", struct.unpack_from("<i", b, o)[0] * 18, o + 4).reshape(-1, 18)
        self.line, self.s = rows[:, :3], rows[:, 3]
        q = self.line[:, [0, 2]]
        way = np.roll(q, -1, 0) - np.roll(q, 1, 0)
        way /= np.linalg.norm(way, axis=1)[:, None]
        self.left = np.stack([way[:, 1], -way[:, 0]], 1)
        # how far the road's sides are from the line (more than 8 m: where the pit lane joins)
        self.to_left, self.to_right = (np.minimum(extra[:, k], 8).astype(float) for k in (5, 6))
        self.length = float(self.s[-1] + np.linalg.norm(q[0] - q[-1]))
        model = kn5io.Model(os.path.join(base, lay + ".kn5"))
        names = sorted((k for k in model.dummies if k.startswith("AC_START_")), key=lambda k: int(k[9:]))
        self.grid = [np.array(model.dummies[k]).reshape(4, 4)[3, :3] for k in names[:race["karts"]]]
        if len(self.grid) < race["karts"]:
            sys.exit("%d karts, but the grid has %d places" % (race["karts"], len(self.grid)))
        with open(os.path.join(base, "ui", lay, "ui_track.json"), encoding="utf-8-sig", errors="replace") as f:
            self.geo = [float(x) for x in json.load(f)["geotags"]]

    def at(self, s, side, up):
        def f(a):
            return float(np.interp(s % self.length, self.s, a, period=self.length))
        left = np.array([f(self.left[:, 0]), f(self.left[:, 1])])
        left /= np.hypot(*left)
        side += (f(self.to_left) - f(self.to_right)) / 2
        return [round(f(self.line[:, 0]) + left[0] * side, 3), round(f(self.line[:, 1]) + up, 3),
                round(f(self.line[:, 2]) + left[1] * side, 3)]

    def along(self, p):
        """How far along the lap a point is; just before the line: negative."""
        s = float(self.s[np.argmin(np.hypot(self.line[:, 0] - p[0], self.line[:, 2] - p[2]))])
        return s if s < self.length * 0.6 else s - self.length

    def inside(self, s):
        """The side a corner's inside is on: 1 left, -1 right."""
        a, b, c = (np.array(self.at(s + d, 0, 0))[[0, 2]] for d in (-12, 0, 12))
        u, v = b - a, c - b
        return 1 if u[1] * v[0] - u[0] * v[1] > 0 else -1


def lift(p, up):
    return [round(float(p[0]), 3), round(float(p[1] + up), 3), round(float(p[2]), 3)]


def plan(conf):
    """The shots -> program.json, what the camera app plays. eye and look: a curve through points on the track; kart_eye
    and kart_look: points on a kart (right of it, ahead, up), pick saying which: "pole", or the one with the most karts
    ahead of it (1) or behind it (-1). trigger: the shot starts when a kart with pack others close behind it is lead
    seconds from s metres along the lap."""
    lap, times, places = Lap(conf["race"]), conf["times"], conf["places"]
    day, late, night = times["day"], times["late"], times["night"]
    shots = []

    def shot(name, seconds, fov, hours=day, **k):
        two = [list(x) if isinstance(x, (tuple, list)) else [x, x] for x in (hours, fov)]
        shots.append(dict(name=name, seconds=round(seconds + 2 * PAD, 2), hours=two[0], fov=two[1], **k))

    def corner(name, place, seconds, fov, hours=day, off=7.5, up=2.0):
        i = lap.inside(place)
        shot(name, seconds, fov, hours, trigger=dict(s=place, lead=2.8, pack=3),
             eye=[lap.at(place + 3, i * off, up + 0.2), lap.at(place + 5, i * off, up)],
             look=[lap.at(place - 15, 0, 0.4), lap.at(place - 7, 0, 0.4), lap.at(place + 3, 0, 0.3)])

    def beside(name, place, seconds, fov, hours=day, before=20, lead=2.0, up=1.0):
        shot(name, seconds, fov, hours, trigger=dict(s=place["at"] - before, lead=lead, pack=3),
             eye=[lap.at(place["at"], place["side"], up)], look=[lap.at(place["look"], 0, 0.5)])

    def on_kart(name, seconds, fov, pick, eye, look, hours=day, **k):
        shot(name, seconds, fov, hours, pick=pick, kart_eye=eye, kart_look=look, **k)

    # the grid: row(i) is between a row's two karts, 0 the front one (before the first and past the last: as if it went on)
    rows = len(lap.grid) // 2
    mids = [(lap.grid[2 * i] + lap.grid[2 * i + 1]) / 2 - [0, 0.1, 0] for i in range(rows)]
    step = (mids[-1] - mids[0]) / (rows - 1)

    def row(i):
        return mids[0] + step * i
    front, back = lap.along(row(0)), lap.along(row(rows - 1))
    middle = np.array([(lap.line[:, 0].min() + lap.line[:, 0].max()) / 2, np.median(lap.line[:, 1]),
                       (lap.line[:, 2].min() + lap.line[:, 2].max()) / 2])
    radius = max(np.ptp(lap.line[:, 0]), np.ptp(lap.line[:, 2])) / 2
    behind = np.array(lap.at(back - 9, 0, 0))
    way = row(rows - 1) - behind
    way[1] = 0
    way /= np.linalg.norm(way)
    fly = [lift(behind - way * d, up) for d, up in ((85, 58), (48, 34), (17, 14), (0, 4.6))]
    fly_look = [lift(middle * 0.5 + row(0) * 0.5, 0), lift(row(0), 0), lift(row(rows / 3), 0), lift(row(rows / 2), 0.5)]
    chase = [[0, 2.5, 0.4], [0, 2.5, 0.4]]

    shot("arrive", 8, (42, 50), settle=6, standing=True, eye=fly, look=fly_look)
    dolly = np.linspace(rows - 0.5, 1.5, 5)
    shot("grid", 6, 50, standing=True, eye=[lift(row(i), 1.15) for i in dolly], look=[lift(row(i - 3), 0.6) for i in dolly])
    shot("front_row", 5, (30, 26), standing=True, look=[lap.at(front - 5.5, x, 0.5) for x in (0.2, 0, -0.2)],
         eye=[lap.at(front + 12.5, 3.2, 0.75), lap.at(front + 12.5, 0, 0.8), lap.at(front + 12.5, -2.8, 0.95)])
    on_kart("engine", 4, 38, "pole", [[1.25, -1.35, 1.0], [0.55, -1.6, 0.85]], [[0.42, -0.3, 0.52], [0.38, -0.3, 0.52]],
            standing=True)
    shot("lights", 6.5, (34, 40), lights=2.2, eye=[lap.at(front + 17, 4.6, 0.9)], look=[lap.at(front - 7, 0.3, 0.6)])
    corner("first", places["first"], 7, 46)
    on_kart("chase", 6, 55, 1, [[0.5, -3.4, 1.35], [-0.5, -3.0, 1.2]], chase)
    corner("hairpin", places["hairpin"], 7, 42)
    on_kart("front", 6, 40, -1, [[1.3, 3.6, 0.7], [-0.6, 3.4, 0.8]], [[0, -1.5, 0.4], [0, -1.5, 0.4]])
    beside("straight", places["straight"], 7, (18, 22), lead=3)
    on_kart("side", 6, 45, -1, [[-2.7, 1.6, 0.65], [-2.7, -0.2, 0.7]], [[0.2, 0, 0.42], [0.2, -0.4, 0.42]], late, settle=5)
    corner("late", places["late"], 7, 42, late)
    last = places.get("last")
    if isinstance(last, dict):
        beside("last", last, 7, (26, 30), late, lead=1.8, up=0.9)
    elif last is not None:
        corner("last", last, 6, 40, late, off=6.5, up=1.0)
    on_kart("engine_late", 6, 42, 1, [[0.95, -1.5, 0.95], [0.6, -1.5, 0.9]], [[0.38, -0.3, 0.5], [0.36, -0.2, 0.5]], late)

    def sky(bearing, up):
        a = np.radians(bearing)
        return lift(middle + np.array([-np.sin(a), 0, np.cos(a)]) * radius * 1.45, radius * up)
    shot("dusk", 9, 45, times["dusk"], eye=[sky(places["sweep"] - 14, 0.62), sky(places["sweep"] + 14, 0.6)],
         look=[lift(middle, -2)])
    beside("floods", dict(at=5, side=4.6, look=-34), 7, (30, 34), night, before=39, lead=1.4, up=1.2)
    on_kart("engine_night", 6, 44, -1, [[1.3, 1.0, 0.95], [1.1, 0.8, 0.9]], [[0.35, -0.6, 0.5], [0.35, -0.6, 0.5]], night)
    corner("night", places["night"], 7, 42, night, off=6.8, up=1.4)
    on_kart("chase_night", 6, 55, 1, [[-0.5, -3.2, 1.3], [0.4, -3.0, 1.2]], chase, night)
    shot("away", 11, (50, 42), (night, night + 0.5), eye=fly[::-1], look=fly_look[::-1])

    program = dict(track=conf["race"]["track"], layout=conf["race"]["layout"], karts=len(lap.grid), geo=lap.geo,
                   lap=lap.length, pad=PAD, patience=round(lap.length / 12), lights=True, shots=shots)
    os.makedirs(OUT, exist_ok=True)
    with open(PROGRAM, "w", encoding="utf-8") as f:
        json.dump(program, f, indent=1)
    draw_plan(lap, program)
    log("%d shots, %.0f s, on a lap of %.0f m: %s" % (len(shots), sum(s["seconds"] - 2 * PAD for s in shots), lap.length,
                                                      os.path.join(OUT, "plan.png")))
    return program


def draw_plan(lap, program):
    q = lap.line[:, [0, 2]]
    lo, hi = q.min(0) - 25, q.max(0) + 25
    k = 1500 / max(hi - lo)

    def xy(p):
        return (hi[0] - p[0]) * k, (hi[1] - p[-1]) * k          # north up: x runs west
    im = Image.new("RGB", tuple(int(v) for v in (hi - lo) * k), (34, 48, 36))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(os.path.join(FONTS, "arial.ttf"), 17)
    for side in (lap.to_left, -lap.to_right):
        edge = [xy(p) for p in q + lap.left * side[:, None]]
        d.line(edge + edge[:1], fill=(225, 225, 225), width=2)
    for s in range(0, int(lap.length), 25):
        x, y = xy(lap.at(s, 0, 0))
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 220, 0))
        d.text((x + 5, y - 9), str(s), fill=(255, 220, 0), font=font)
    for p in lap.grid:
        x, y = xy(p)
        d.rectangle([x - 3, y - 3, x + 3, y + 3], outline=(0, 210, 255))
    for s in program["shots"]:
        if "trigger" in s:
            a, b = xy(s["eye"][-1]), xy(s["look"][-1])
            d.line([a, b], fill=(255, 120, 90), width=2)
            d.ellipse([a[0] - 5, a[1] - 5, a[0] + 5, a[1] + 5], fill=(255, 120, 90))
            d.text((a[0] + 8, a[1] + 6), s["name"], fill=(255, 160, 130), font=font)
    im.save(os.path.join(OUT, "plan.png"))


# --- record ---------------------------------------------------------------------------------------------------------

class Restored:
    """Files changed for the recording, their old ones kept in OUT/before until they are put back; what a run that died
    left there is put back by the next one."""

    def __init__(self):
        self.dir = os.path.join(OUT, "before")
        self.list = os.path.join(self.dir, "files.json")
        self.files = {}
        if os.path.exists(self.list):
            with open(self.list, encoding="utf-8") as f:
                self.files = json.load(f)
            log("the last run didn't end: putting its files back")
            self.put_back()

    def keep(self, path):
        os.makedirs(self.dir, exist_ok=True)
        kept = os.path.join(self.dir, "%d_%s" % (len(self.files), os.path.basename(path)))
        there = os.path.exists(path)
        if there:
            shutil.copyfile(path, kept)
        self.files[path] = kept if there else None
        with open(self.list, "w", encoding="utf-8") as f:
            json.dump(self.files, f, indent=1)

    def put_back(self):
        for path, kept in self.files.items():
            if kept:
                shutil.copyfile(kept, path)
            elif os.path.exists(path):
                os.remove(path)
        if self.files:
            log("put back:", ", ".join(os.path.basename(p) for p in self.files))
        self.files = {}
        shutil.rmtree(self.dir, ignore_errors=True)


def race_ini(race, geo):
    ini = vr.RACE_INI.format(track=race["track"], layout=race["layout"], car=race["kart"], skin=race["skin"], lat=geo[0],
                             lon=geo[1], offset=round(race["utc_offset"] * 3600))
    for a, b in (("CARS=1\n", "CARS=%d\n" % race["karts"]), ("LAPS=2\n", "LAPS=60\n"),
                 ("AI_LEVEL=100", "AI_LEVEL=%d" % race["level"]), ("NAME=3_clear", "NAME=" + race["weather"])):
        if a not in ini:
            sys.exit("the kart repository's RACE_INI has changed: no %r in it" % a)
        ini = ini.replace(a, b)
    for i in range(1, race["karts"]):
        ini += ("[CAR_%d]\nSETUP=\nSKIN=%s\nMODEL=%s\nMODEL_CONFIG=\nBALLAST=0\nRESTRICTOR=0\nDRIVER_NAME=Kart %d\n"
                "NATIONALITY=Brazil\nNATION_CODE=BRA\nAI_LEVEL=%d\nAI_AGGRESSION=0\n"
                % (i, race["skin"], race["kart"], i + 1, race["level"] - i // 3))
    return ini


def csp_settings(restored, wanted):
    """Custom Shaders Patch's settings, "file:SECTION/KEY=value" each, changed until the files are put back."""
    for item in wanted:
        name, section, key, value = re.fullmatch(r"([^:]+):([^/]+)/([^=]+)=(.*)", item).groups()
        path = os.path.join(vr.AC_CFG, "extension", name + ".ini")
        if path not in restored.files:
            restored.keep(path)
        ini = configparser.ConfigParser(strict=False, interpolation=None)
        ini.optionxform = str
        ini.read(path, encoding="utf-8")
        if not ini.has_section(section):
            ini.add_section(section)
        ini.set(section, key, value)
        with open(path, "w", encoding="utf-8") as f:
            ini.write(f, space_around_delimiters=False)


class ObsFilm(vr.Obs):
    """OBS set up for the film, in a profile of its own (the player's aren't touched): 4K 60, HEVC in 10 bit HLG. A game
    capture in the scene is hidden while it records: the screen's capture is what is filmed."""

    def __init__(self):
        super().__init__()
        self.hidden = []
        was = self.ask("GetProfileList")
        if self.ask("GetRecordStatus")["outputActive"] or self.ask("GetStreamStatus")["outputActive"]:
            sys.exit("OBS is recording or streaming: stop it first")
        self.before = was["currentProfileName"]
        if self.before == OBS_PROFILE:
            self.before = next(p for p in was["profiles"] if p != OBS_PROFILE)
        atexit.register(self.put_back)
        if OBS_PROFILE not in was["profiles"]:
            self.ask("CreateProfile", profileName=OBS_PROFILE)
            time.sleep(1)
        video = dict(BaseCX=3840, BaseCY=2160, OutputCX=3840, OutputCY=2160, FPSType=0, FPSCommon=FPS, ColorFormat="P010",
                     ColorSpace="2100HLG", ColorRange="Full", SdrWhiteLevel=240, HdrNominalPeakLevel=446)
        output = dict(RecType="Standard", RecFilePath=TAKES.replace("\\", "/"), RecFormat2="hybrid_mp4",
                      RecEncoder="obs_nvenc_hevc_tex", RecTracks=1, Track1Bitrate=320)
        for part, values in (("Output", dict(Mode="Advanced")), ("AdvOut", output), ("Video", video)):
            for k, v in values.items():
                self.ask("SetProfileParameter", parameterCategory=part, parameterName=k, parameterValue=str(v))
        for path in glob.glob(os.path.join(os.environ["APPDATA"], "obs-studio", "basic", "profiles", "*", "basic.ini")):
            with open(path, encoding="utf-8-sig") as f:
                ours = "Name=" + OBS_PROFILE in f.read()
            if ours:
                with open(os.path.join(os.path.dirname(path), "recordEncoder.json"), "w", encoding="utf-8") as f:
                    json.dump(dict(rate_control="CBR", bitrate=RECORD_KBPS, profile="main10", bf=2, keyint_sec=1), f)
        for name in (self.before, OBS_PROFILE):          # there and back: OBS reads the settings when it changes profile
            self.ask("SetCurrentProfile", profileName=name)
            time.sleep(1)
        self.scene = self.client.get_current_program_scene().current_program_scene_name
        for item in self.ask("GetSceneItemList", sceneName=self.scene)["sceneItems"]:
            if item["inputKind"] == "game_capture" and item["sceneItemEnabled"]:
                self.hidden.append(item["sceneItemId"])
                self.client.set_scene_item_enabled(self.scene, item["sceneItemId"], False)

    def ask(self, request, **data):
        return self.client.send(request, data or None, raw=True)

    def check_capture(self):
        """The kart's check, up to 3 times: the screen's capture takes a moment to come in."""
        for again in (True, True, False):
            try:
                return super().check_capture()
            except SystemExit:
                if not again:
                    raise
            time.sleep(2)

    def put_back(self):
        while self.hidden:
            self.client.set_scene_item_enabled(self.scene, self.hidden.pop(), True)
        if self.ask("GetProfileList")["currentProfileName"] != self.before:
            self.ask("SetCurrentProfile", profileName=self.before)
            time.sleep(1)
        if OBS_PROFILE in self.ask("GetProfileList")["profiles"]:
            self.ask("RemoveProfile", profileName=OBS_PROFILE)
            log("OBS's profile again:", self.ask("GetProfileList")["currentProfileName"])


def play(program, obs, app, process):
    """The race, the camera app playing the shots: the take, with when each cut and each shot came."""
    def status():
        try:
            with open(os.path.join(app, "status.txt"), encoding="utf-8") as f:
                return f.read().split("\n")[:-1]
        except OSError:
            return []
    launched = time.time()
    while not status():
        if process.poll() is not None or time.time() > launched + 300:
            sys.exit("the game didn't load the camera app (is Custom Shaders Patch installed?)")
        time.sleep(0.5)
    log(status()[0])
    if not status()[0].startswith("loaded %s/%s," % (program["track"], program["layout"])):
        sys.exit("the game loaded another track: something changed race.ini")
    guard = vr.FrontGuard("acs.exe", obs)
    guard.insist()
    time.sleep(max(vr.TOAST_AFTER_FOCUS, launched + vr.STEAM_TOAST - time.time()))        # Steam's notice gone
    guard.insist()
    obs.check_capture()
    obs.start()
    log("recording")
    time.sleep(1)
    with open(os.path.join(app, "begin.txt"), "w", encoding="utf-8") as f:
        f.write("1")
    take, seen, end = dict(cuts=[], shots=[]), 0, time.time() + 1500
    while process.poll() is None and time.time() < end:
        lines = status()
        now = obs.timecode() if len(lines) > seen else 0
        for line in lines[seen:]:
            if "field" not in line:
                log("%.2f" % now, line)
            w = line.split()
            if w[0] in ("cut", "shot"):
                take["cuts" if w[0] == "cut" else "shots"].append(dict(index=int(w[1]) - 1, name=w[2], timecode=now))
        seen = max(seen, len(lines))
        if lines and lines[-1] == "done":
            break
        guard.check()
        time.sleep(0.01)
    else:
        log("THE GAME STOPPED BEFORE THE LAST SHOT")
    take["recording"] = obs.stop()
    for s in take["shots"]:
        a, b = s["timecode"] - 0.5, s["timecode"] + program["shots"][s["index"]]["seconds"] + 1.5
        if any(p < b and q > a for p, q in guard.lost):
            log("RECORD AGAIN: another window was over the game during", s["name"])
    return take


def record(conf, program, only=None, trial=False):
    if vw.stuck_game():
        sys.exit("a game is stuck closing: restart Windows")
    if vr.running("acs.exe") or vr.running(vr.BNG_EXE):
        sys.exit("a game is running: close it first")
    race = conf["race"]
    if not os.path.isdir(os.path.join(vr.AC_ROOT, "content", "cars", race["kart"], "skins", race["skin"])):
        sys.exit("the kart %s (skin %s) isn't installed in the game" % (race["kart"], race["skin"]))
    if only:
        unknown = set(only) - {s["name"] for s in program["shots"]}
        if unknown:
            sys.exit("no shot called %s" % ", ".join(sorted(unknown)))
        program = dict(program, shots=[s for s in program["shots"] if s["name"] in only])
        program["lights"] = any("lights" in s for s in program["shots"])
    os.makedirs(TAKES, exist_ok=True)
    number = 1 + max((int(os.path.basename(f)[:-5]) for f in glob.glob(os.path.join(TAKES, "*.json"))), default=0)
    base = os.path.join(TAKES, str(number))
    restored = Restored()
    obs = vr.NoObs() if trial else ObsFilm()
    vw.ensure_running(os.getpid())
    app = os.path.join(vr.AC_ROOT, "apps", "lua", "race_video")
    shutil.rmtree(app, ignore_errors=True)
    process, take = None, None
    try:
        shutil.copytree(APP, app)
        with open(os.path.join(app, "program.json"), "w", encoding="utf-8") as f:
            json.dump(program, f)
        ini = os.path.join(vr.AC_CFG, "race.ini")
        restored.keep(ini)
        with open(ini, "w", encoding="utf-8") as f:
            f.write(race_ini(race, program["geo"]))
        csp_settings(restored, conf.get("game", {}).get("csp", []))
        process = subprocess.Popen([os.path.join(vr.AC_ROOT, "acs.exe")], cwd=vr.AC_ROOT)
        log("the game started")
        take = play(program, obs, app, process)
    finally:
        if process and process.poll() is None:
            vr.close_window("acs.exe")
            try:
                process.wait(60)
            except subprocess.TimeoutExpired:
                log("THE GAME IS STILL OPEN: close it yourself")
        restored.put_back()
        if not trial:
            obs.put_back()
        if os.path.exists(os.path.join(app, "status.txt")):
            shutil.copyfile(os.path.join(app, "status.txt"), base + ("_trial" if trial else "") + ".txt")
        shutil.rmtree(app, ignore_errors=True)
    if trial:
        return
    for _ in range(40):                                  # OBS holds the file a moment longer
        try:
            os.replace(take["recording"], base + ".mp4")
            break
        except OSError:
            time.sleep(0.5)
    else:
        sys.exit("can't rename %s" % take["recording"])
    take["program"] = program
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(take, f, indent=1)
    log("take %d: %s, %.1f GB" % (number, base + ".mp4", os.path.getsize(base + ".mp4") / 1e9))
    find_cuts(number)
    into_edit(conf, number)
    sheet(number)
    with open(base + ".txt", encoding="utf-8") as f:
        late = re.findall(r"^shot \d+ (\S+)(?:(?!^shot ).)*?^  late frames (\d+)", f.read(), re.M | re.S)
    slow = [name for name, frames_late in late if int(frames_late) > 5]
    if slow:
        log("too much for the graphics card: film them again a step lower, record --only %s --dlss 0.6667 (or 0.5)"
            % ",".join(slow))


# --- the takes ------------------------------------------------------------------------------------------------------

def frames(path, start, seconds, size, colour=False, fps=None):
    """A stretch of a film, decoded small on the graphics card: grey pictures, or colour ones as a normal screen has them."""
    look = "scale=%d:%d:flags=area" % size
    if fps:
        look = "fps=%.5f:start_time=0," % fps + look
    if colour:
        look += (",zscale=t=linear:npl=250,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:desat=0,"
                 "zscale=t=bt709:m=bt709:r=pc")
    r = subprocess.run([vc.ffmpeg_exe(), "-v", "error", "-hwaccel", "cuda", "-ss", "%.4f" % start, "-t", "%.4f" % seconds,
                        "-i", path, "-an", "-vf", look + (",format=rgb24" if colour else ",format=gray"), "-f", "rawvideo",
                        "-"], capture_output=True, check=False)
    if not r.stdout:
        sys.exit("can't read %s: %s" % (path, r.stderr[-500:].decode(errors="replace")))
    return np.frombuffer(r.stdout, np.uint8).reshape((-1, size[1], size[0]) + ((3,) if colour else ()))


def changes(grey):
    return np.array([np.abs(a.astype(np.int16) - b).mean() for a, b in zip(grey, grey[1:], strict=False)])


def repeated(change):
    """Which frames repeat the one before: they change far less than those around them, and than those right beside them
    (a camera starting or stopping changes little for a while)."""
    def beside(k):
        return min(change[max(0, k - 3):k].max(initial=0), change[k + 1:k + 4].max(initial=0))
    return np.array([change[k] < 0.12 * np.median(change[max(0, k - FPS):k + FPS]) + 0.02 and change[k] < 0.35 * beside(k)
                     for k in range(len(change))])


def load_take(number):
    with open(os.path.join(TAKES, "%d.json" % number), encoding="utf-8") as f:
        return json.load(f), os.path.join(TAKES, "%d.mp4" % number)


def find_cuts(number):
    """Where each shot is in the take's file: its frames run a little behind the logged times, by as much as its cut."""
    take, path = load_take(number)

    def one(cut):
        a = max(0, cut["timecode"] - 1.5)
        d = changes(frames(path, a, 4, (172, 72)))
        k = int(d.argmax())
        return cut["index"], d[k], a + (k + 1) / FPS - cut["timecode"]
    with ThreadPoolExecutor(4) as ex:
        found = list(ex.map(one, take["cuts"]))
    usual = float(np.median([late for _, change, late in found if change >= 12] or [0]))
    late = {i: x if change >= 12 and abs(x - usual) < 0.5 else usual for i, change, x in found}
    for s in take["shots"]:
        s["start"] = round(s["timecode"] + late[s["index"]] + PAD, 4)
        s["length"] = round(take["program"]["shots"][s["index"]]["seconds"] - 2 * PAD, 2)
    with open(os.path.join(TAKES, "%d.json" % number), "w", encoding="utf-8") as f:
        json.dump(take, f, indent=1)


def read_edit():
    if not os.path.exists(EDIT):
        return {}
    with open(EDIT, "rb") as f:
        return tomllib.load(f)


def into_edit(conf, number):
    edit = read_edit()
    if edit:
        shutil.copyfile(EDIT, EDIT.replace(".toml", "_before.toml"))
    take, _ = load_take(number)
    edit.update({s["name"]: [number, 0, s["length"]] for s in take["shots"]})
    with open(PROGRAM, encoding="utf-8") as f:
        names = [s["name"] for s in json.load(f)["shots"]]
    with open(EDIT, "w", encoding="utf-8") as f:
        f.write("# %s: each shot's take, and the part of it used, from and to (s: the numbers on the take's sheet).\n"
                "# A shot without its line isn't in the film.\n" % conf["film"]["title"])
        f.writelines("%s = [%d, %g, %g]\n" % (n, *edit[n]) for n in names if n in edit)


def draw_sheet(rows, size, out):
    im = Image.new("RGB", (size[0] * max(len(r) for r in rows), size[1] * len(rows)))
    d = ImageDraw.Draw(im)
    for y, r in enumerate(rows):
        for x, (picture, label) in enumerate(r):
            im.paste(Image.fromarray(picture), (x * size[0], y * size[1]))
            d.text((x * size[0] + 5, y * size[1] + 3), label, fill=(255, 255, 0), stroke_width=1, stroke_fill=(0, 0, 0))
    im.save(out, quality=88)
    log("look at", out)


def sheet(number):
    """Ten pictures along each of the take's shots, and how many of its frames were repeated (the game too slow)."""
    take, path = load_take(number)
    size, n = (320, 180), 10

    def one(s):
        rep = repeated(changes(frames(path, s["start"], s["length"], (480, 270))))
        pics = frames(path, s["start"], s["length"], size, True, n / s["length"])[:n]
        return (s["name"], int(rep.sum())), [(p, "%s %.1f" % (s["name"], (k + 0.5) * s["length"] / n))
                                             for k, p in enumerate(pics)]
    with ThreadPoolExecutor(3) as ex:
        done = list(ex.map(one, take["shots"]))
    log("repeated frames:", ", ".join("%s %d" % c for c, _ in done if c[1]) or "none")
    draw_sheet([r for _, r in done], size, os.path.join(TAKES, "%d.jpg" % number))


# --- compose --------------------------------------------------------------------------------------------------------

def card(name, lines, height, center=False):
    """Lines of words, the first the biggest, white with a soft shadow -> an HLG picture the frame's size."""
    im = Image.new("RGBA", (3840, 2160))
    d = ImageDraw.Draw(im)
    rows = []
    for i, line in enumerate(lines):
        big = i == 0
        font = ImageFont.truetype(os.path.join(FONTS, "segoeuib.ttf" if big else "seguisb.ttf"),
                                  200 if big else 94 if i == 1 else 72)
        rows.append((line, font, d.textbbox((0, 0), line, font=font)))
    tall = sum(b[3] - b[1] for _, _, b in rows) + 56 * (len(rows) - 1)
    y = (2160 - tall) / 2 if center else 2160 - 190 - tall
    for line, font, b in rows:
        x = (3840 - b[2] + b[0]) / 2 if center else 190
        d.text((x - b[0], y - b[1]), line, font=font, fill=(255, 255, 255, 255))
        y += b[3] - b[1] + 56
    shadow = im.getchannel("A").filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(min(255, v * 1.5) * 0.75))
    under = Image.new("RGBA", im.size, (0, 0, 0, 0))
    under.putalpha(shadow)
    under.alpha_composite(im)
    out = os.path.join(PARTS, name + ".png")
    under.save(out)
    vc.hlg_picture(out, out, height)
    return out


def film_path(conf, preview=False):
    return os.path.join(OUT, conf["film"]["file"] + (" (preview)" if preview else "") + ".mp4")


def compose(conf, preview=False):
    edit = read_edit()
    if not edit:
        sys.exit("no %s: record first" % EDIT)
    with open(PROGRAM, encoding="utf-8") as f:
        names = [s["name"] for s in json.load(f)["shots"]]
    unknown = set(edit) - set(names)
    if unknown:
        sys.exit("edit.toml: no shot called %s" % ", ".join(sorted(unknown)))
    board = []
    for n in names:
        if n in edit:
            number, a, b = edit[n]
            take, path = load_take(number)
            s = next((s for s in take["shots"] if s["name"] == n), None)
            if s is None or not 0 <= a < b <= s["length"] + 0.01:
                sys.exit("edit.toml: take %d has no %s from %g to %g s" % (number, n, a, b))
            board.append((n, path, s["start"] + a, round((b - a) * FPS) / FPS))
    shutil.rmtree(PARTS, ignore_errors=True)
    os.makedirs(PARTS)
    size = (1280, 720) if preview else (3840, 2160)
    opening = card("opening", conf["film"]["opening"], size[1])
    closing = card("closing", conf["film"]["closing"], size[1], center=True)
    ff = vc.ffmpeg_exe()
    encoder = vc.pick_encoder(ff)
    quality = vc.encoder_args(encoder, preview)
    if encoder == "hevc_nvenc" and not preview:
        quality = ["-c:v", encoder, "-preset", "p7", "-tune", "hq", *FILM_RATE, "-profile:v", "main10", "-pix_fmt", "p010le",
                   "-g", str(FPS)]

    def part(i):
        _, path, start, secs = board[i]
        first, last = i == 0, i == len(board) - 1
        graph = "[0:v]%s,scale=%d:%d:flags=lanczos,format=yuv420p10le" % (vc.TAGS, *size)
        words = []
        if first or last:
            words = ["-loop", "1", "-framerate", str(FPS), "-i", opening if first else closing]
            fade = ("fade=in:st=1.6:d=0.7:alpha=1,fade=out:st=%.2f:d=0.7:alpha=1" % (secs - 1.6) if first
                    else "fade=in:st=2.2:d=0.7:alpha=1")
            graph = ("[1:v]format=gbrap16le,%s,scale=out_color_matrix=bt2020nc:out_range=pc,format=yuva444p10le,"
                     "setparams=range=pc:color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc[words];"
                     "%s[film];[film][words]overlay=0:0:format=yuv420p10:shortest=0" % (fade, graph))
        if first:
            graph += ",fade=in:st=0:d=0.8"
        if last:
            graph += ",fade=out:st=%.2f:d=1.4" % (secs - 1.4)
        fade_in, fade_out = 0.8 if first else 0.05, 1.8 if last else 0.05
        sound = "[0:a]afade=in:st=0:d=%g,afade=out:st=%.3f:d=%g[a]" % (fade_in, secs - fade_out, fade_out)
        out = os.path.join(PARTS, "%02d.mov" % i)
        code, err = vc.run([ff, "-hide_banner", "-y", "-ss", "%.4f" % start, "-t", "%.4f" % (secs + 0.5), "-i", path, *words,
                            "-filter_complex", "%s,%s[v];%s" % (graph, vc.TAGS, sound), "-map", "[v]", "-map", "[a]",
                            "-t", "%.4f" % secs, "-frames:v", str(round(secs * FPS)), "-r", str(FPS), *quality,
                            *vc.HDR_TAGS, "-c:a", "pcm_s16le", out])
        if code:
            sys.exit(err[-2500:])
        return out
    with ThreadPoolExecutor(3) as ex:
        parts = list(ex.map(part, range(len(board))))
    listed = os.path.join(PARTS, "list.txt")
    with open(listed, "w", encoding="utf-8") as f:
        f.writelines("file '%s'\n" % p.replace("\\", "/") for p in parts)
    film = film_path(conf, preview)
    code, err = vc.run([ff, "-hide_banner", "-y", "-f", "concat", "-safe", "0", "-i", listed, "-c:v", "copy",
                        "-bsf:v", vc.HEVC_TAGS, "-tag:v", "hvc1", *vc.HDR_TAGS, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ar", "48000", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", film])
    if code:
        sys.exit(err[-2500:])
    shutil.rmtree(PARTS)
    log("%s: %.1f s, %.0f MB" % (film, sum(b[3] for b in board), os.path.getsize(film) / 1e6))


def check(conf, preview=False):
    film = film_path(conf, preview)
    ff = vc.ffmpeg_exe()
    _, about = vc.run([ff, "-hide_banner", "-i", film])
    for line in about.splitlines():
        if re.search("Duration|Stream", line):
            print("   ", line.strip()[:180])
    small = frames(film, 0, 3600, (480, 270))
    rep = repeated(changes(small))
    choppy = {"%d:%02d" % divmod(k // FPS, 60): int(rep[k:k + FPS].sum()) for k in range(0, len(rep), FPS)}
    dark = sorted({int(k) // FPS for k in np.where(small.mean((1, 2)) < 8)[0]})
    log("repeated frames by second:", {k: v for k, v in choppy.items() if v} or "none", "- black at second", dark)
    _, sound = vc.run([ff, "-hide_banner", "-i", film, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    log("loudness %s LUFS, peak %s dBFS" % (re.findall(r"I:\s+(\S+) LUFS", sound)[-1],
                                            re.findall(r"Peak:\s+(\S+)", sound)[-1]))
    seconds, size = len(small) / FPS, (384, 216)
    at = np.linspace(0.8, seconds - 1.8, 56)
    with ThreadPoolExecutor(3) as ex:
        pics = list(ex.map(lambda t: (frames(film, t, 0.1, size, True)[0], "%.1f" % t), at))
    draw_sheet([pics[i:i + 8] for i in range(0, 56, 8)], size, os.path.join(OUT, "film.jpg"))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", nargs="?", choices=("plan", "record", "sheet", "compose", "check"))
    p.add_argument("--only", type=lambda s: s.split(","), help="record: only these shots (a,b)")
    p.add_argument("--dlss", type=float, help="record: DLSS's quality in place of video/race.toml's (1 the best, 0.5)")
    p.add_argument("--trial", action="store_true", help="record: play the shots without recording")
    p.add_argument("--preview", action="store_true", help="compose, check: a small, quick film")
    p.add_argument("--take", type=int, help="sheet: the take's number")
    a = p.parse_args()
    conf = settings()
    if a.dlss:
        csp = conf.setdefault("game", {}).setdefault("csp", [])
        csp.append("graphics_adjustments:FSR/QUALITY_DLSS=%g" % a.dlss)            # (the last one counts)
    if a.step in (None, "plan", "record"):
        program = plan(conf)
        if a.step != "plan":
            record(conf, program, a.only, a.trial)
    if a.step == "sheet":
        sheet(a.take or max(int(os.path.basename(f)[:-5]) for f in glob.glob(os.path.join(TAKES, "*.json"))))
    if a.step == "compose" or a.step is None and not a.trial:
        compose(conf, a.preview)
    if a.step == "check" or a.step is None and not a.trial:
        check(conf, a.preview)


if __name__ == "__main__":
    main()
