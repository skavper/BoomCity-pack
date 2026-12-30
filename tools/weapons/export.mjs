// Writes the 3D weapons into the pack.   usage: node tools/weapons/export.mjs <Gennie folder>
// specs/ holds the models as Gennie saved them; Gennie's own code paints and converts them.
import { readdirSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { crc32, deflateSync } from "node:zlib";
import { POSES } from "./poses.mjs";

const here = import.meta.dirname, assets = join(here, "../../pack/assets/boomcity");
const gennie = resolve(process.argv[2] ?? "");

async function loadGennie() {
  const { rolldown } = await import(pathToFileURL(createRequire(join(gennie, "package.json")).resolve("rolldown")));
  const model = join(gennie, "src/renderer/lib/model").replaceAll("\\", "/");
  const bundle = await rolldown({
    input: "entry",
    cwd: gennie,
    platform: "node",
    resolve: { alias: { "@shared": join(gennie, "src/shared") } },
    plugins: [{
      name: "entry",
      resolveId: (id) => (id === "entry" ? id : undefined),
      load: (id) => (id === "entry" ? `export { bake } from "${model}/bake.ts"; export { toMinecraftModel } from "${model}/minecraft.ts";` : undefined),
    }],
  });
  const file = join(tmpdir(), `gennie-${process.pid}.mjs`);
  await bundle.write({ file, format: "esm" });
  return import(pathToFileURL(file));
}

function toPng({ width, height, data }) {
  const chunk = (type, body) => {
    const content = Buffer.concat([Buffer.from(type), body]);
    const [length, check] = [Buffer.alloc(4), Buffer.alloc(4)];
    length.writeUInt32BE(body.length);
    check.writeUInt32BE(crc32(content));
    return Buffer.concat([length, content, check]);
  };
  const header = Buffer.alloc(13);
  header.writeUInt32BE(width, 0);
  header.writeUInt32BE(height, 4);
  header.set([8, 6], 8); // 8 bits, RGBA
  const rows = Array.from({ length: height }, (_, y) => Buffer.concat([Buffer.alloc(1), Buffer.from(data.subarray(y * width * 4, (y + 1) * width * 4))]));
  return Buffer.concat([Buffer.from("89504e470d0a1a0a", "hex"), chunk("IHDR", header), chunk("IDAT", deflateSync(Buffer.concat(rows), { level: 9 })), chunk("IEND", Buffer.alloc(0))]);
}

function write(path, content) {
  const file = join(assets, path);
  mkdirSync(join(file, ".."), { recursive: true });
  writeFileSync(file, content);
}

const { bake, toMinecraftModel } = await loadGennie();
for (const file of readdirSync(join(here, "specs"))) {
  const name = file.replace(".json", "");
  const spec = JSON.parse(readFileSync(join(here, "specs", file), "utf8"));
  const baked = bake(spec);
  const model = { ...toMinecraftModel(baked, `boomcity:item/weapon/${name}`), display: POSES[name](spec) };
  write(`models/weapon/${name}.json`, JSON.stringify(model));
  write(`textures/item/weapon/${name}.png`, toPng(baked.atlas));
  write(`items/${name}.json`, `${JSON.stringify({ model: { type: "minecraft:model", model: `boomcity:weapon/${name}` } }, null, 1)}\n`);
  console.log(name, model.elements.length, "cuboids, texture", baked.atlas.width);
}
