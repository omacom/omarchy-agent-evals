import { readFileSync, realpathSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { Type } from "typebox";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const gate = fileURLToPath(new URL("./gate.py", import.meta.url));
const skill = fileURLToPath(new URL("./SKILL.md", import.meta.url));

export default function (pi: ExtensionAPI) {
  let steps = 0;
  const budget = Number(process.env.EVAL_COMPUTER_STEPS);
  const imageRoot = join(process.env.XDG_RUNTIME_DIR!, "omarchy-computer");
  const browser = Boolean(process.env.EVAL_BROWSER_ORIGIN);

  pi.on("tool_call", () => {
    steps += 1;
    if (steps > budget) return { block: true, reason: "The task's tool budget is spent. Give your final answer." };
  });

  pi.registerTool({
    name: "bash",
    label: "Bash",
    description: "Run one " + (browser ? "omarchy agent browser" : "omarchy computer") +
      " command. Quote arguments as in bash. Commands have no shell expansions or pipelines.",
    parameters: Type.Object({ command: Type.String() }),
    executionMode: "sequential",
    async execute(_id, { command }, signal) {
      const result = await pi.exec("/usr/bin/python3", [gate, command], { signal, timeout: 30000 });
      const output = [result.stdout.trimEnd(), result.stderr.trimEnd()].filter(Boolean).join("\n");
      const blocked = result.code === 125;
      const exit = blocked ? 1 : result.code;
      const text = exit ? output + "\nExit code " + exit : output;
      return { content: [{ type: "text", text: text || "(no output)" }], details: { exit, blocked } };
    },
  });

  pi.registerTool({
    name: "read",
    label: "Read",
    description: "Read the omarchy-computer skill or open a screenshot returned by omarchy computer screenshot.",
    parameters: Type.Object({ path: Type.String() }),
    executionMode: "sequential",
    async execute(_id, { path }, _signal, _update, ctx) {
      try {
        const file = realpathSync(resolve(ctx.cwd, path.replace(/^~\//, process.env.HOME + "/")));
        if (file === skill) {
          return { content: [{ type: "text", text: readFileSync(file, "utf8") }], details: {} };
        }
        const name = basename(file);
        if (dirname(file) !== imageRoot || !/^screenshot-[\d-]+\.(png|jpg)$/.test(name)) {
          throw new Error("path outside screenshot directory");
        }
        return {
          content: [{ type: "image", data: readFileSync(file).toString("base64"), mimeType: name.endsWith(".png") ? "image/png" : "image/jpeg" }],
          details: {},
        };
      } catch {
        return { content: [{ type: "text", text: "Open a path returned by omarchy computer screenshot." }], details: {} };
      }
    },
  });
}
