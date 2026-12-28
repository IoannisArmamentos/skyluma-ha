// Tests of the dashboard card, run by tests/test_card.py with Node's own test runner.
// No browser and no library: `describe` and `render` are plain functions, and
// the element runs on the few parts of a page it uses.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const COMPONENT = new URL("../../custom_components/skyluma/", import.meta.url);
const SOURCE = readFileSync(new URL("www/skyluma-card.js", COMPONENT), "utf8");
const WORDS = JSON.parse(readFileSync(new URL("translations/en.json", COMPONENT), "utf8")).entity;

/* ---------- The parts of a page the element uses ---------- */

class FakeNode {
  constructor() {
    this.listeners = {};
    this.className = "";
    this.textContent = "";
    this.html = "";
    this.drawn = 0;
  }
  set innerHTML(html) {
    this.html = html;
    this.found = {};
    this.drawn += 1;
  }
  get innerHTML() {
    return this.html;
  }
  addEventListener(type, listener) {
    this.listeners[type] = listener;
  }
  querySelector(selector) {
    if (!this.html.includes(selector.replace(/^\[(.*)\]$/, "$1").replace(/^#(.*)$/, 'id="$1"'))) return null;
    const found = (this.found[selector] ??= { attributes: {} });
    found.setAttribute = (name, value) => (found.attributes[name] = String(value));
    found.focus = () => (this.focused = selector);
    return found;
  }
  querySelectorAll() {
    return [];
  }
}
globalThis.HTMLElement = class {
  attachShadow() {
    const nodes = { view: new FakeNode(), said: new FakeNode() };
    this.shadowRoot = Object.assign(new FakeNode(), { activeElement: null, getElementById: (id) => nodes[id] });
    return this.shadowRoot;
  }
  dispatchEvent(event) {
    (this.events ??= []).push(event);
  }
};
const defined = new Map();
globalThis.customElements = { get: (name) => defined.get(name), define: (name, element) => defined.set(name, element) };
globalThis.window = {};

// As a data URL, because Node takes a .js file for a module only in newer versions.
const { ADVICE, STYLES, checkConfig, describe, render, resolveLocation } = await import(
  `data:text/javascript;base64,${Buffer.from(SOURCE).toString("base64")}`
);
const Card = defined.get("skyluma-card");

/* ---------- A Home Assistant with SkyLuma locations ---------- */

const RECOMMENDATION = "ventilation_recommendation";
const LAUNDRY = "laundry_drying";
const RIDING = "motorcycle_riding";
const words = (state) => WORDS[state.entity_id.split(".")[0]][state.role];

function entities(changes = {}) {
  const activity = {
    state: "favourable",
    attributes: {
      summary: "Dry for 4 hours · Start by 16:00",
      explanation: "Favourable for starting now.",
      today_summary: "Start by 16:00 · Dry",
      tomorrow_summary: null,
      attribution: "Weather data by Open-Meteo.com (CC BY 4.0).",
    },
  };
  const all = {
    [RECOMMENDATION]: {
      state: "ventilate",
      attributes: {
        summary: "High indoor PM2.5 · 38 μg/m³",
        explanation: "Ventilate briefly: indoor PM2.5 is high.",
        reasons: ["indoor_pm25_elevated"],
        indoor_pm25: 38,
        indoor_pm25_status: "fresh",
        outdoor_pm25: 8.5,
        outdoor_pm25_status: "fresh",
        outdoor_pm25_kind: "forecast",
      },
    },
    [LAUNDRY]: activity,
    [RIDING]: activity,
    feedback_status: { state: "active", attributes: { ratings: 0, ratings_needed: 3 } },
    min_outdoor_temperature: { state: "13.0", attributes: {} },
    too_cold: { domain: "button", state: "unknown", attributes: {} },
  };
  for (const [role, change] of Object.entries(changes)) {
    if (change === null) delete all[role];
    else
      all[role] = {
        ...all[role],
        ...change,
        attributes: { ...all[role]?.attributes, ...change.attributes },
      };
  }
  return all;
}

/** `places` maps the ID of a device to the changes of its entities. */
function home(places = { one: {} }) {
  const hass = {
    entities: { "sensor.other": { entity_id: "sensor.other", platform: "other", device_id: "x" } },
    devices: {},
    states: {},
    user: { is_admin: true },
    calls: [],
    formatEntityState: (state) => words(state).state?.[state.state] ?? { unavailable: "Unavailable" }[state.state] ?? state.state,
    formatEntityName: (state) => words(state).name,
    formatEntityAttributeName: (state, key) => words(state).state_attributes[key].name,
    formatEntityAttributeValue: (state, key, value = state.attributes[key]) =>
      words(state).state_attributes[key].state?.[value] ?? String(value),
    async callService(...call) {
      this.calls.push(call);
    },
  };
  for (const [place, changes] of Object.entries(places)) {
    hass.devices[place] = { name: `SkyLuma ${place}`, name_by_user: null };
    for (const [role, { domain = "sensor", ...state }] of Object.entries(entities(changes))) {
      // Not what the integration would call it: the card must not guess IDs.
      const entity_id = `${domain}.renamed_${place}_${role.length}_${role[0]}`;
      hass.entities[entity_id] = { entity_id, platform: "skyluma", device_id: place, translation_key: role };
      hass.states[entity_id] = { entity_id, role, ...state };
    }
  }
  return hass;
}
const change = (hass, changes) => ({ ...hass, states: { ...hass.states, ...home({ one: changes }).states } });
const pick = (view, role) => view.advice.find((item) => item.role === role);
const text = (html) => html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
const styles = Object.keys(STYLES);

/* ---------- Tests ---------- */

test("every state of an advice has a look, and only those", () => {
  for (const [role, { looks }] of Object.entries(ADVICE)) {
    assert.deepEqual(Object.keys(looks).sort(), Object.keys(WORDS.sensor[role].state).sort());
  }
});

test("a state that is added later is shown in grey, in Home Assistant's words", () => {
  const item = pick(describe(home({ one: { [RECOMMENDATION]: { state: "new_state" } } }), {}), RECOMMENDATION);
  assert.deepEqual([item.said, item.icon], ["new_state", "help"]);
});

test("the only location is found without being chosen", () => {
  assert.deepEqual(resolveLocation(home(), {}), { deviceId: "one" });
  assert.equal(describe(home(), {}).place, "SkyLuma one");
});

test("of several locations none is taken without being asked", () => {
  const hass = home({ one: {}, two: {} });
  assert.match(describe(hass, {}).problem, /several/);
  assert.equal(describe(hass, { device_id: "two" }).place, "SkyLuma two");
});

test("a location that is gone is not replaced by the one that is left", () => {
  assert.match(describe(home(), { device_id: "gone" }).problem, /no longer exists/);
  assert.match(describe(home({}), { device_id: "gone" }).problem, /No SkyLuma location/);
});

test("the name the user gave a location is used", () => {
  const hass = home();
  hass.devices.one.name_by_user = "Cabin";
  assert.equal(describe(hass, {}).place, "Cabin");
});

for (const role of Object.keys(ADVICE)) {
  test(`${role} can be switched off, and its entity can be disabled`, () => {
    const off = describe(home(), { [ADVICE[role].option]: false });
    const disabled = describe(home({ one: { [role]: null } }), {});
    for (const view of [off, disabled]) {
      assert.deepEqual(view.advice.map((item) => item.role), Object.keys(ADVICE).filter((one) => one !== role));
    }
  });
}

test("without ventilation there is no feedback and no question about sensors", () => {
  const view = describe(home(), { ventilation: false });
  assert.deepEqual([view.feedback, view.checkSensors], [null, false]);
});

test("a card with everything switched off says so", () => {
  assert.match(describe(home(), { ventilation: false, laundry: false, riding: false }).problem, /Nothing to show/);
});

test("both PM2.5 values are shown side by side, the forecast marked as one", () => {
  const { air } = pick(describe(home(), {}), RECOMMENDATION);
  assert.deepEqual(air, [
    { label: "Indoor PM2.5", value: "38", note: "" },
    { label: "Outdoor PM2.5", value: "8.5", note: "Forecast" },
  ]);
});

test("zero is a value", () => {
  const { air } = pick(describe(home({ one: { [RECOMMENDATION]: { attributes: { outdoor_pm25: 0 } } } }), {}), RECOMMENDATION);
  assert.equal(air[1].value, "0");
});

test("a missing value is never a number, and says why it is not there", () => {
  for (const [status, word] of [["missing", "Missing"], ["stale", "Outdated"], ["invalid", "Invalid"]]) {
    const attributes = { indoor_pm25: null, indoor_pm25_status: status, reasons: [`indoor_pm25_${status}`] };
    const { air } = pick(describe(home({ one: { [RECOMMENDATION]: { state: "insufficient_data", attributes } } }), {}), RECOMMENDATION);
    assert.deepEqual(air[0], { label: "Indoor PM2.5", value: null, note: word });
    assert.equal(air[1].value, "8.5");
  }
});

test("no comparison when it is not what the advice waits for, or when there is nothing to compare", () => {
  const without = { indoor_pm25: null, indoor_pm25_status: "missing" };
  const humidity = { state: "ventilate", attributes: { ...without, reasons: ["indoor_humidity_high"] } };
  const nothing = { state: "insufficient_data", attributes: { ...without, outdoor_pm25: null, outdoor_pm25_status: "stale" } };
  for (const one of [humidity, nothing]) {
    assert.equal(pick(describe(home({ one: { [RECOMMENDATION]: one } }), {}), RECOMMENDATION).air, null);
  }
});

test("the reason is the integration's own, for no sensor and for a silent one", () => {
  for (const summary of ["No indoor PM2.5 sensor", "No indoor PM2.5 data"]) {
    const attributes = { summary, indoor_pm25: null, indoor_pm25_status: "missing", reasons: ["indoor_pm25_missing"] };
    const hass = home({ one: { [RECOMMENDATION]: { state: "insufficient_data", attributes }, feedback_status: { state: "no_recommendation" } } });
    const view = describe(hass, {});
    assert.equal(pick(view, RECOMMENDATION).reason, summary);
    assert.equal(view.checkSensors, true);
    assert.equal(describe({ ...hass, user: { is_admin: false } }, {}).checkSensors, false);
  }
});

test("missing outdoor data is no question about indoor sensors", () => {
  const change = { state: "insufficient_data", attributes: { reasons: ["outdoor_pm25_missing"] } };
  assert.equal(describe(home({ one: { [RECOMMENDATION]: change } }), {}).checkSensors, false);
});

test("behaviour never depends on the words of a sentence", () => {
  const strange = { attributes: { summary: "No indoor PM2.5 sensor. Keep windows closed", explanation: "Too cold, unavailable" } };
  const plain = describe(home(), {});
  const view = describe(home({ one: { [RECOMMENDATION]: strange, [LAUNDRY]: strange } }), {});
  assert.deepEqual([view.feedback, view.checkSensors, view.offline], [plain.feedback, plain.checkSensors, plain.offline]);
  assert.deepEqual(view.advice.map((item) => item.color), plain.advice.map((item) => item.color));
});

test("Too cold is offered only while the Feedback sensor says a rating counts", () => {
  const offered = { active: "It was too cold", previous: "Last time was too cold" };
  for (const state of Object.keys(WORDS.sensor.feedback_status.state)) {
    const { feedback } = describe(home({ one: { feedback_status: { state } } }), {});
    assert.equal(feedback?.press ? feedback.text : undefined, offered[state], state);
  }
  for (const change of [{ too_cold: null }, { too_cold: { state: "unavailable" } }, { feedback_status: null }]) {
    assert.equal(describe(home({ one: change }), {}).feedback, null);
  }
});

test("an earlier recommendation can be rated whatever the advice is now", () => {
  const view = describe(home({ one: { [RECOMMENDATION]: { state: "do_not_ventilate" }, feedback_status: { state: "previous" } } }), {});
  assert.equal(view.feedback.text, "Last time was too cold");
});

test("a rating is confirmed with the count, or with the minimum it raised", () => {
  const rated = (ratings) =>
    describe(home({ one: { feedback_status: { state: "already_rated", attributes: { ratings } } } }), {}).feedback.rated;
  assert.equal(rated(1), "Already rated · 1/3");
  assert.equal(rated(0), "Already rated · Minimum outdoor temperature: 13.0");
});

test("a time ahead is shown unless now is a good time", () => {
  const tomorrow = { today_summary: null, tomorrow_summary: "Start by 10:00 · Dry" };
  const next = (change) => pick(describe(home({ one: { [LAUNDRY]: change } }), {}), LAUNDRY).next;
  assert.equal(next({}), null);
  assert.deepEqual(next({ state: "unfavourable" }), { label: "Today", text: "Start by 16:00 · Dry" });
  assert.deepEqual(next({ state: "unfavourable", attributes: tomorrow }), { label: "Tomorrow", text: "Start by 10:00 · Dry" });
  assert.equal(next({ state: "unfavourable", attributes: { today_summary: null } }), null);
});

test("an activity that cannot be judged has the integration's words for it", () => {
  const item = pick(describe(home({ one: { [LAUNDRY]: { state: "unknown" } } }), {}), LAUNDRY);
  assert.deepEqual([item.said, item.icon], ["Not enough data", "help"]);
});

test("one part that is unavailable leaves the others", () => {
  const view = describe(home({ one: { [LAUNDRY]: { state: "unavailable", attributes: { summary: undefined } } } }), {});
  assert.equal(view.offline, null);
  assert.equal(pick(view, LAUNDRY).said, "Unavailable");
  assert.equal(pick(view, RIDING).said, "Favourable");
});

test("when nothing is available there is one message and no action", () => {
  const gone = Object.fromEntries([...Object.keys(ADVICE), "feedback_status", "too_cold"].map((role) => [role, { state: "unavailable" }]));
  const view = describe(home({ one: gone }), {});
  for (const style of styles) {
    const html = render(view, style);
    assert.equal(html.match(/Unavailable/g).length, 1);
    assert.doesNotMatch(html, /<button|undefined|null/);
  }
});

test("both styles say the same and offer the same", () => {
  const situations = [
    {},
    { [RECOMMENDATION]: { state: "do_not_ventilate" }, [LAUNDRY]: { state: "unfavourable" }, feedback_status: { state: "previous" } },
    { [RECOMMENDATION]: { state: "insufficient_data", attributes: { indoor_pm25: null, indoor_pm25_status: "missing", reasons: ["indoor_pm25_missing"] } } },
    { feedback_status: { state: "already_rated", attributes: { ratings: 2 } } },
  ];
  const buttons = (html) => [...html.matchAll(/data-key="([^"]+)"/g)].map((one) => one[1]).sort();
  const said = (html) => text(html).split(" ").sort().join(" ");
  for (const one of situations) {
    const view = describe(home({ one }), {});
    const [compact, tiles] = styles.map((style) => render(view, style, new Set([RIDING])));
    assert.equal(said(compact), said(tiles));
    assert.deepEqual(buttons(compact), buttons(tiles));
    assert.doesNotMatch(compact + tiles, /undefined|null|NaN/);
  }
});

test("the limits of the riding advice and the credit are always there", () => {
  const view = describe(home(), {});
  for (const style of styles) {
    const html = render(view, style, new Set([RIDING]));
    assert.match(html, /the state of the road and official warnings are not known/);
    assert.equal(html.match(/Weather data by Open-Meteo/g).length, 1);
    assert.match(html, /creativecommons\.org/);
  }
});

test("what a name or a sentence holds is text, not markup", () => {
  const bad = `<img src=x onerror="alert(1)">`;
  const hass = home({ one: { [RECOMMENDATION]: { attributes: { summary: bad, explanation: bad } } } });
  hass.devices.one.name_by_user = bad;
  for (const style of styles) assert.doesNotMatch(render(describe(hass, {}), style), /<img/);
});

test("a wrong configuration is refused", () => {
  for (const bad of [{ card_style: "wide" }, { card_style: "toString" }, { device_id: ["one"] }, { riding: "no" }, null]) {
    assert.throws(() => checkConfig(bad));
  }
  for (const good of [{}, { card_style: "", device_id: null }, { type: "custom:skyluma-card", card_style: "tiles", device_id: "one", riding: false }]) checkConfig(good);
});

test("the picker starts with compact, and with the location only when there is one", () => {
  assert.deepEqual(Card.getStubConfig(home()), { device_id: "one", card_style: "compact" });
  assert.deepEqual(Card.getStubConfig(home({ one: {}, two: {} })), { card_style: "compact" });
  const [offer] = window.customCards;
  const hass = home({ two: {} });
  const id = (role) => Object.values(hass.entities).find((one) => one.translation_key === role).entity_id;
  assert.equal(offer.getEntitySuggestion(hass, id(LAUNDRY)).config.device_id, "two");
  assert.equal(offer.getEntitySuggestion(hass, id("feedback_status")), null);
  assert.equal(offer.getEntitySuggestion(hass, "sensor.other"), null);
});

test("every field of the editor has a label", () => {
  const { schema, computeLabel } = Card.getConfigForm();
  assert.deepEqual(schema.map(({ name }) => name), ["device_id", "card_style", "ventilation", "laundry", "riding"]);
  assert.ok(schema.every((field) => computeLabel(field)));
});

test("each source is credited once, whichever entities there are", () => {
  const weather = "Weather data by Open-Meteo.com (CC BY 4.0).";
  const air = "Air quality forecast from CAMS by Open-Meteo.com (CC BY 4.0).";
  const all = {
    [RIDING]: { attributes: { attribution: `${weather} ${air}` } },
    outdoor_temperature: { state: "18", attributes: { attribution: weather } },
    outdoor_pm25: { state: "8", attributes: { attribution: air } },
  };
  const credits = (changes, config = {}) => describe(home({ one: { ...all, ...changes } }), config).credits.join(" ");
  assert.equal(credits({}), `${weather} ${air}`);
  assert.equal(credits({}, { riding: false }), `${weather} ${air}`);
  assert.equal(credits({ [RIDING]: null }), `${weather} ${air}`);
  assert.equal(credits({ [RIDING]: null, outdoor_temperature: null, outdoor_pm25: null }), weather);
});

/* ---------- The element ---------- */

function place(hass, config = {}) {
  const card = new Card();
  card.setConfig(config);
  card.hass = hass;
  return card;
}
const press = (card, dataset) => card._view.listeners.click({ target: { closest: () => ({ dataset }) } });

test("without a style the card is compact, and the style changes with the configuration", () => {
  assert.equal(place(home(), { card_style: "" })._view.className, "compact");
  const card = place(home());
  assert.equal(card._view.className, "compact");
  press(card, { toggle: LAUNDRY });
  card.setConfig({ card_style: "tiles", riding: false });
  assert.equal(card._view.className, "tiles");
  assert.doesNotMatch(card._view.html, /data-key="motorcycle_riding"/);
  assert.match(card._view.html, /data-key="laundry_drying"[^>]*\s+aria-expanded="true"/);
});

test("opening shows the details in place, without drawing the card anew", () => {
  const card = place(home());
  const { drawn } = card._view;
  const [button, more] = [`[data-key="${LAUNDRY}"]`, `#more-${LAUNDRY}`];
  press(card, { toggle: LAUNDRY });
  assert.deepEqual([card._view.found[button].attributes["aria-expanded"], card._view.found[more].hidden], ["true", false]);
  press(card, { toggle: LAUNDRY });
  assert.deepEqual([card._view.found[button].attributes["aria-expanded"], card._view.found[more].hidden], ["false", true]);
  assert.equal(card._view.drawn, drawn);
});

test("two cards do not share anything", () => {
  const hass = home({ one: {}, two: {} });
  const [a, b] = [place(hass, { device_id: "one" }), place(hass, { device_id: "two", card_style: "tiles" })];
  press(a, { toggle: LAUNDRY });
  for (const card of [a, b]) card.setConfig({ ...card._config, riding: false });
  assert.match(a._view.html, /aria-expanded="true"/);
  assert.doesNotMatch(b._view.html, /aria-expanded="true"/);
  assert.match(b._view.html, /SkyLuma two/);
});

test("the card is drawn again only when something it shows has changed", () => {
  const hass = home();
  const card = place(hass);
  const { drawn } = card._view;
  card.hass = { ...hass, states: { ...hass.states, "sensor.other": { state: "5" } } };
  assert.equal(card._view.drawn, drawn);
  card.hass = change(hass, { [LAUNDRY]: { state: "unfavourable" } });
  assert.equal(card._view.drawn, drawn + 1);
});

test("translations that arrive late are shown", () => {
  const hass = home();
  const card = place({ ...hass, formatEntityState: (state) => state.state });
  assert.match(card._view.html, /class="title">ventilate</);
  card.hass = hass;
  assert.match(card._view.html, /class="title">Ventilate briefly</);
});

test("the location comes back by itself after the integration was reloaded", () => {
  const hass = home();
  const card = place(hass);
  const gone = Object.fromEntries(Object.entries(hass.states).map(([id, state]) => [id, { ...state, state: "unavailable" }]));
  card.hass = { ...hass, states: gone };
  assert.match(card._view.html, /Unavailable/);
  card.hass = hass;
  assert.match(card._view.html, /Ventilate briefly/);
});

test("a rating is sent once, confirmed aloud, and the focus stays in the card", async () => {
  const hass = home();
  const card = place(hass);
  card.shadowRoot.activeElement = { dataset: { key: "rate" } };
  const entity = describe(hass, {}).feedback.press;
  press(card, { press: entity });
  press(card, { press: entity });
  assert.match(card._view.html, /data-key="rate"[^>]*aria-disabled="true"/);
  await new Promise(setImmediate);
  assert.deepEqual(hass.calls, [["button", "press", { entity_id: entity }]]);
  card.hass = change(hass, { feedback_status: { state: "already_rated", attributes: { ratings: 1 } } });
  assert.equal(card.shadowRoot.getElementById("said").textContent, "Already rated · 1/3");
  await new Promise(setImmediate);
  assert.equal(card._view.focused, `[data-key="${RECOMMENDATION}"]`);
});

test("a rating that is refused can be given again and is not confirmed", async () => {
  const hass = { ...home(), callService: () => Promise.reject(new Error("refused")) };
  const card = place(hass);
  press(card, { press: describe(hass, {}).feedback.press });
  await new Promise(setImmediate);
  assert.match(card._view.html, /data-key="rate"[^>]*aria-disabled="false"/);
  assert.equal(card.shadowRoot.getElementById("said").textContent, "");
});
