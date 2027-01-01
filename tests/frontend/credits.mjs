// Writes the credits of the card for tests/test_languages.py, in every language of the user:
// for the providers on standard input when the ventilation advice names them, and for the
// attributions there when only one other entity tells the source.
import { readFileSync } from "node:fs";

const SOURCE = readFileSync(new URL("../../custom_components/skyluma/www/skyluma-card.js", import.meta.url));
const { TEXTS, describe, render } = await import(`data:text/javascript;base64,${SOURCE.toString("base64")}`);
const { providers, attributions } = JSON.parse(readFileSync(0, "utf8"));
const words = Object.fromEntries(
  ["formatEntityState", "formatEntityName", "formatEntityAttributeName", "formatEntityAttributeValue"].map((name) => [name, () => "x"]),
);

function credit(language, advice, other = {}) {
  const roles = {
    ventilation_recommendation: { outdoor_temperature: 18, outdoor_pm25: 8, ...advice },
    wind_speed: other,
  };
  const entries = Object.keys(roles).map((role) => [`sensor.${role}`, role]);
  const hass = {
    ...words,
    language,
    devices: { one: { name: "Home" } },
    entities: Object.fromEntries(
      entries.map(([entity_id, translation_key]) => [entity_id, { entity_id, translation_key, platform: "skyluma", device_id: "one" }]),
    ),
    states: Object.fromEntries(entries.map(([entity_id, role]) => [entity_id, { entity_id, state: "ventilate", attributes: roles[role] }])),
  };
  return /<div class="credits">.*<\/div>/s.exec(render(describe(hass, {}), "compact"))[0];
}

const all = Object.keys(TEXTS).map((language) => [
  language,
  {
    named: Object.fromEntries(providers.map((weather_provider) => [weather_provider, credit(language, { weather_provider })])),
    recognised: attributions.map((attribution) => credit(language, {}, { attribution })),
    unnamed: credit(language, {}),
  },
]);
console.log(JSON.stringify(Object.fromEntries(all)));
