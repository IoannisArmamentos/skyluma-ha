// Writes the dashboard for the `hass` and the configurations on standard input, for tests/test_credits.py.
import { readFileSync } from "node:fs";

const SOURCE = readFileSync(new URL("../../custom_components/skyluma/www/skyluma-card.js", import.meta.url));
const { buildDashboard } = await import(`data:text/javascript;base64,${SOURCE.toString("base64")}`);
const { hass, configs } = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify(configs.map((config) => buildDashboard(hass, config))));
