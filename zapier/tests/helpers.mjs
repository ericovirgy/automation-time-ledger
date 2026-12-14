import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
export const ROOT = path.resolve(__dirname, "..", "..");

export function readText(relativePath) {
  return fs.readFileSync(path.join(ROOT, relativePath), "utf8");
}

export function readJson(relativePath) {
  return JSON.parse(readText(relativePath));
}

export function runZapier(relativePath, inputData) {
  const code = readText(relativePath);
  const context = vm.createContext({
    inputData: Object.assign({}, inputData),
    output: undefined,
    console: console
  });
  vm.runInContext(code, context, { filename: relativePath, timeout: 5000 });
  return JSON.parse(JSON.stringify(context.output));
}

export function loadWorkflow(relativePath) {
  return readJson(relativePath);
}

export function getNode(workflow, nodeName) {
  const node = workflow.nodes.find((candidate) => candidate.name === nodeName);
  if (!node) throw new Error("Node not found: " + nodeName);
  return node;
}

function cloneJson(value) {
  return JSON.parse(JSON.stringify(value));
}

export function runN8nCode(workflow, nodeName, options = {}) {
  const node = getNode(workflow, nodeName);
  const code = node.parameters.jsCode;
  const rawInput = Array.isArray(options.input) ? options.input : [];
  const inputItems = rawInput.map((json) => ({ json: cloneJson(json) }));
  const inputApi = {
    all: () => inputItems.map((item) => ({ json: cloneJson(item.json) })),
    first: () => (inputItems.length ? { json: cloneJson(inputItems[0].json) } : undefined),
    last: () => (inputItems.length ? { json: cloneJson(inputItems[inputItems.length - 1].json) } : undefined),
    item: inputItems.length ? { json: cloneJson(inputItems[0].json) } : undefined
  };
  const nodeOutputs = options.nodes || {};
  const $ = function (referencedName) {
    if (!(referencedName in nodeOutputs)) {
      throw new Error("Referenced node output not mocked: " + referencedName);
    }
    const raw = nodeOutputs[referencedName];
    const rows = Array.isArray(raw) ? raw : [raw];
    return {
      first: () => ({ json: cloneJson(rows[0]) }),
      last: () => ({ json: cloneJson(rows[rows.length - 1]) }),
      all: () => rows.map((row) => ({ json: cloneJson(row) }))
    };
  };
  const execution = "execution" in options ? options.execution : { id: "exec-test-001" };
  let nowObject = null;
  if (options.now !== undefined) {
    const nowMs = options.now instanceof Date ? options.now.getTime() : Number(options.now);
    nowObject = {
      toMillis: () => nowMs,
      toISO: () => new Date(nowMs).toISOString()
    };
  }
  const env = options.env || {};
  const runner = new Function("$input", "$", "$execution", "$now", "$env", code);
  const result = runner(inputApi, $, execution, nowObject, env);
  if (!Array.isArray(result)) throw new Error("Code node did not return an array");
  return result.map((item) => cloneJson(item.json));
}
