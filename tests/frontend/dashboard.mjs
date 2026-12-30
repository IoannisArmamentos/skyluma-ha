// Writes the dashboard for the `hass` and the configurations on standard input, for tests/test_credits.py,
// each with whether the script takes OpenWeather's logo to be shown.
import { readFileSync } from "node:fs";

const SOURCE = readFileSync(new URL("../../custom_components/skyluma/www/skyluma-card.js", import.meta.url));
const { buildDashboard, showsLogo } = await import(`data:text/javascript;base64,${SOURCE.toString("base64")}`);
const { hass, configs } = JSON.parse(readFileSync(0, "utf8"));
const pages = configs.map((config) => {
  const page = { dark: false, credited: [] };
  return { ...buildDashboard(hass, config, page), logo: page.credited.some((one) => showsLogo(hass, one)) };
});
console.log(JSON.stringify(pages));
