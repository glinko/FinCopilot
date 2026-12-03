import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import openapiTS, { astToString } from "openapi-typescript";

const input = new URL("../../docs/api/openapi.json", import.meta.url);
const output = new URL("src/schema.d.ts", import.meta.url);
const schema = JSON.parse(await readFile(input, "utf8"));
const generated = astToString(await openapiTS(schema, { alphabetize: true }));
if (process.argv.includes("--check")) {
  if (await readFile(output, "utf8") !== generated) {
    console.error("Generated TypeScript contract drift; run make generate-api-client.");
    process.exit(1);
  }
  console.log("TypeScript contract matches local OpenAPI.");
} else {
  await writeFile(output, generated);
  console.log(`Generated ${fileURLToPath(output).split(/[\\/]/).slice(-2).join("/")}`);
}
