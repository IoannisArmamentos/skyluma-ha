// Writes the words of the card in every language, for tests/test_languages.py.
import { readFileSync } from "node:fs";

const SOURCE = readFileSync(new URL("../../custom_components/skyluma/www/skyluma-card.js", import.meta.url));
const { TEXTS } = await import(`data:text/javascript;base64,${SOURCE.toString("base64")}`);
console.log(JSON.stringify(TEXTS));
