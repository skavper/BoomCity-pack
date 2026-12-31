// Writes data.json and texture.png beside each spec.json.   usage: node tools/lobbybar/gennie/export.mjs <Gennie folder>
// spec.json is a model as Gennie saved it; its own code paints and converts it here. Afterwards run make.py, props.py and build.py.
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { crc32, deflateSync } from "node:zlib";

const here = import.meta.dirname;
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

const { bake, toMinecraftModel } = await loadGennie();
for (const { name } of readdirSync(here, { withFileTypes: true }).filter((d) => d.isDirectory())) {
  const baked = bake(JSON.parse(readFileSync(join(here, name, "spec.json"), "utf8")));
  const boxes = toMinecraftModel(baked, "").elements.map(({ name, ...box }, i) => ({ ...(baked.parts[i].group && { group: baked.parts[i].group }), ...box }));
  writeFileSync(join(here, name, "data.json"), `[${boxes.map((b) => JSON.stringify(b)).join(",\n")}]\n`);
  writeFileSync(join(here, name, "texture.png"), toPng(baked.atlas));
  console.log(name, boxes.length, "boxes, texture", baked.atlas.width);
}
