// The README's and overtake.gg's renders (docs/renders): the track as the Top Race Editor renders it (its src/engine-window/render.ts, the AC build's
// models, sun, shadows, sky and grass), from the Assetto Corsa build in build/ac: the whole circuit from above, the grid from behind and the paddock seen
// back from turn 1, the last two placed from the rental layout's AI line.
// North up. Run by render.mjs, in Electron.
import { resolve } from "node:path";
import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { readAiFile } from "../../../top-race-editor/src/engine/acai";
import { northOf } from "../../../top-race-editor/src/engine/compass";
import { layoutViews, overview, type Shot, trackScene, type V3, type View } from "../../../top-race-editor/src/engine/trackrender";
import { render } from "../../../top-race-editor/src/engine-window/render";

const ROOT = resolve(__dirname, "../..");
const AC = `${ROOT}/build/ac/content/tracks/techspeed_taruma`;
const OUT = `${ROOT}/docs/renders`;
const SIZE: [number, number] = [1920, 1080];
/** metres: the grid's camera behind the start, to the side and up; the paddock's ahead of the start, to the side and up */
const SIDE = { back: 75, across: -16, up: 9 };
const BACK = { ahead: 30, across: -22, up: 11 };
const files = {
	read: async (p: string) => new Uint8Array(readFileSync(p)),
	list: async (d: string) => readdirSync(d),
	size: async (p: string) => statSync(p).size,
	exists: async (p: string) => existsSync(p),
	write: async (p: string, b: Uint8Array) => writeFileSync(p, b),
};
const lineOf = (l: string, file = "fast_lane"): V3[] => {
	const ai = readAiFile(new Uint8Array(readFileSync(`${AC}/${l}/ai/${file}.ai`)));
	const out: V3[] = [];
	for (let i = 0; i + 2 < ai.points.length; i += 3) out.push([ai.points[i] as number, ai.points[i + 1] as number, ai.points[i + 2] as number]);
	return out;
};

async function main() {
	const layouts = ["rental_2s", "rental", "short"];
	const north = await northOf(files as never, ROOT);
	const { scene, drawn } = await trackScene(files as never, AC, layouts);
	const lines = new Map(layouts.map((l) => [l, lineOf(l)]));
	const light = layoutViews(scene, drawn, lines, SIZE, north).get("rental") as View;
	const add = (a: V3, b: V3, k = 1): V3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
	const along = (line: V3[], i: number, j: number): V3 => {
		const [a, b] = [line.at(i) as V3, line.at(j) as V3];
		const d = Math.hypot(b[0] - a[0], b[2] - a[2]);
		return [(b[0] - a[0]) / d, 0, (b[2] - a[2]) / d];
	};
	const look = (eye: V3, target: V3, fov: number): View => ({ ...light, eye, target, fov });
	// (or the views of a file instead, TRACK_VIEWS: {"out": folder, "layout": "rental", "size": [w, h], "views": [{"name", "eye": [x, y, z], "target", "fov"}]},
	// in the track's metres, fov up and down in degrees, size in pixels (1920 by 1080 if not given): to check a part of the track by eye against a photo)
	const asked = process.env.TRACK_VIEWS;
	if (asked) {
		const job = JSON.parse(readFileSync(asked, "utf8")) as {
			out: string;
			layout?: string;
			size?: [number, number];
			views: { name: string; eye: V3; target: V3; fov: number }[];
		};
		const models = drawn[job.layout ?? "rental"] as string[];
		const made = await render(
			scene,
			job.views.map((v): Shot => ({ ...look(v.eye, v.target, v.fov), models, size: job.size ?? SIZE, format: "jpeg" })),
		);
		made.forEach((b, i) => writeFileSync(`${job.out}/${job.views[i]?.name}.jpg`, b));
		console.log(`rendered ${made.length}`);
		return;
	}
	// (the grid: from behind its last rows, a little to the side and up, down the straight to the start)
	const fast = lines.get("rental") as V3[];
	const ahead = along(fast, -12, 0);
	const side: V3 = [-ahead[2], 0, ahead[0]];
	const start = fast[0] as V3;
	const grid = look(add(add(add(start, ahead, -SIDE.back), side, SIDE.across), [0, 1, 0], SIDE.up), add(start, ahead, -14), 50);
	// (back from turn 1: over the start line, the grid and the paddock behind it)
	const back = look(add(add(add(start, ahead, BACK.ahead), side, BACK.across), [0, 1, 0], BACK.up), add(start, ahead, -30), 55);
	const shots: [string, View, string][] = [
		["1-overview", overview(lines.get("rental_2s") as V3[], { size: SIZE, north, pitch: 38, margin: 0.06 }), "rental_2s"],
		["2-grid", grid, "rental"],
		["3-paddock", back, "rental"],
	];
	const made = await render(
		scene,
		shots.map(([, v, l]): Shot => ({ ...v, models: drawn[l] as string[], size: SIZE, format: "jpeg" })),
	);
	made.forEach((b, i) => writeFileSync(`${OUT}/${shots[i]?.[0]}.jpg`, b));
	console.log(`rendered ${made.length}`);
}

main().then(
	() => require("electron").ipcRenderer.send("done", 0),
	(e) => {
		console.log(`failed: ${e?.stack ?? e}`);
		require("electron").ipcRenderer.send("done", 1);
	},
);
