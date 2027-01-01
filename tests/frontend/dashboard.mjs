// Writes the dashboard for the `hass` and the configurations on standard input, for tests/test_credits.py,
// each with whether the script takes OpenWeather's logo to be shown, and whether the ventilation advice has
// PM2.5 on the card of the first location.
import { readFileSync } from "node:fs";

const SOURCE = readFileSync(new URL("../../custom_components/skyluma/www/skyluma-card.js", import.meta.url));
const { buildDashboard, describe, showsLogo } = await import(`data:text/javascript;base64,${SOURCE.toString("base64")}`);
const { hass, configs } = JSON.parse(readFileSync(0, "utf8"));
// Home Assistant's own words do not matter here.
const words = Object.fromEntries(
  ["formatEntityState", "formatEntityName", "formatEntityAttributeName", "formatEntityAttributeValue"].map((name) => [name, () => "x"]),
);
const pages = configs.map((config) => {
  const page = { dark: false, credited: [] };
  const { advice = [] } = describe({ ...hass, ...words }, config);
  return {
    ...buildDashboard(hass, config, page),
    logo: page.credited.some((one) => showsLogo(hass, one)),
    compared: advice.some(({ air }) => air),
  };
});
console.log(JSON.stringify(pages));
