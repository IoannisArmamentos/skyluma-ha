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

const VOID = new Set(["img", "path"]);
class FakeNode {
  constructor(nodeName, data) {
    Object.assign(this, { nodeName, data, nodeType: data === undefined ? 1 : 3, childNodes: [], listeners: {}, pairs: new Map(), hidden: false });
    this.textContent = "";
  }
  get attributes() {
    return [...this.pairs].map(([name, value]) => ({ name, value }));
  }
  getAttribute(name) {
    return this.pairs.get(name) ?? null;
  }
  hasAttribute(name) {
    return this.pairs.has(name);
  }
  setAttribute(name, value) {
    this.pairs.set(name, String(value));
    if (name === "hidden") this.hidden = true;
  }
  removeAttribute(name) {
    this.pairs.delete(name);
    if (name === "hidden") this.hidden = false;
  }
  get id() {
    return this.pairs.get("id") ?? "";
  }
  get dataset() {
    return Object.fromEntries(this.attributes.filter(({ name }) => name.startsWith("data-")).map(({ name, value }) => [name.slice(5), value]));
  }
  get firstChild() {
    return this.childNodes[0] ?? null;
  }
  get nextSibling() {
    const { childNodes } = this.parent;
    return childNodes[childNodes.indexOf(this) + 1] ?? null;
  }
  insertBefore(node, before) {
    if (node.parent) node.remove();
    this.childNodes.splice(before ? this.childNodes.indexOf(before) : this.childNodes.length, 0, node);
    node.parent = this;
  }
  remove() {
    this.parent.childNodes.splice(this.parent.childNodes.indexOf(this), 1);
    this.parent = undefined;
  }
  get root() {
    return this.parent ? this.parent.root : this;
  }
  get content() {
    return this;
  }
  set innerHTML(html) {
    drawings += 1;
    this.childNodes = [];
    let into = this;
    for (const [, close, open, attributes, text] of html.matchAll(/<(?:\/([\w-]+)|([\w-]+)((?:\s+[\w-]+(?:="[^"]*")?)*)\s*\/?)>|([^<]+)/g)) {
      if (close) {
        if (VOID.has(close)) continue;
        assert.equal(into.nodeName, close, "the HTML is well formed");
        into = into.parent;
        continue;
      }
      const node = new FakeNode(open ?? "#text", text);
      into.insertBefore(node, null);
      for (const [, name, value = ""] of (attributes ?? "").matchAll(/([\w-]+)(?:="([^"]*)")?/g)) node.setAttribute(name, value);
      if (open && !VOID.has(open)) into = node;
    }
    assert.equal(into, this, "every element is closed");
  }
  get html() {
    return this.childNodes
      .map((node) => {
        if (node.nodeType === 3) return node.data;
        const attributes = node.attributes.map(({ name, value }) => ` ${name}="${value}"`).join("");
        return `<${node.nodeName}${attributes}>${node.html}${VOID.has(node.nodeName) ? "" : `</${node.nodeName}>`}`;
      })
      .join("");
  }
  get all() {
    return this.childNodes.flatMap((node) => [node, ...node.all]);
  }
  addEventListener(type, listener) {
    this.listeners[type] = listener;
  }
  closest(name) {
    return this.nodeName === name ? this : (this.parent?.closest(name) ?? null);
  }
  querySelector(selector) {
    const [, name, value] = /^\[([\w-]+)="(.*)"\]$/.exec(selector) ?? [null, "id", selector.slice(1)];
    return this.all.find((node) => node.getAttribute(name) === value) ?? null;
  }
  querySelectorAll(name) {
    return this.all.filter((node) => node.nodeName === name);
  }
  focus(options) {
    Object.assign(this.root, { focused: this, focusOptions: options });
  }
}
let drawings = 0;
globalThis.HTMLElement = class {
  attachShadow() {
    const nodes = { view: new FakeNode("div"), said: new FakeNode("div") };
    this.shadowRoot = {
      addEventListener() {},
      querySelectorAll: () => [],
      getElementById: (id) => (nodes[id] ??= new FakeNode("div")),
      // What is taken off the page loses the focus.
      get activeElement() {
        const { focused } = nodes.view;
        return focused?.root === nodes.view ? focused : null;
      },
    };
    return this.shadowRoot;
  }
  dispatchEvent(event) {
    (this.events ??= []).push(event);
  }
  closest() {
    return this.around ?? null;
  }
  toggleAttribute(name, on) {
    (this.marks ??= {})[name] = on;
  }
};
const defined = new Map();
globalThis.customElements = { get: (name) => defined.get(name), define: (name, element) => defined.set(name, element) };
globalThis.window = {};
globalThis.document = { body: {}, createElement: (name) => new FakeNode(name) };
document.activeElement = document.body;

// As a data URL, because Node takes a .js file for a module only in newer versions.
const {
  ADVICE, GROUPS, STYLES, TEXTS, buildDashboard, buildView, checkConfig, columnsIn, describe, isVisible, render, resolveLocation,
} = await import(
  `data:text/javascript;base64,${Buffer.from(SOURCE).toString("base64")}`
);
const Card = defined.get("skyluma-card");

/* ---------- A Home Assistant with SkyLuma locations ---------- */

const RECOMMENDATION = "ventilation_recommendation";
const BEGAN = "2026-12-28T10:00:00.123456+00:00";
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
    feedback_status: { state: "active", attributes: { ratings: 0, ratings_needed: 3, recommended_at: BEGAN } },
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
      const entity_id = `${domain}.renamed_${place}_${role.length}_${role[0]}${role.at(-1)}`;
      hass.entities[entity_id] = { entity_id, platform: "skyluma", device_id: place, translation_key: role };
      hass.states[entity_id] = { entity_id, role, ...state };
    }
  }
  return hass;
}
const change = (hass, changes) => ({ ...hass, states: { ...hass.states, ...home({ one: changes }).states } });
const pick = (view, role) => view.advice.find((item) => item.role === role);
const text = (html) => html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
const styles = STYLES;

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
  assert.equal(describe(home(), {}).place, "one");
});

test("an entity without a device belongs to no location", () => {
  const hass = home();
  const lone = { entity_id: "sensor.lone", platform: "skyluma", device_id: null, translation_key: LAUNDRY };
  hass.states[lone.entity_id] = { entity_id: lone.entity_id, role: LAUNDRY, state: "unfavourable", attributes: {} };
  const among = { ...hass, entities: { [lone.entity_id]: lone, ...hass.entities, last: { ...lone, entity_id: "sensor.last" } } };
  assert.deepEqual(resolveLocation(among, {}), { deviceId: "one" });
  assert.deepEqual(describe(among, {}), describe(hass, {}));
  assert.deepEqual(buildDashboard(among, {}), buildDashboard(hass, {}));
  const [offer] = window.customCards;
  assert.equal(offer.getEntitySuggestion(among, lone.entity_id), null);
  // Alone it is no location either.
  assert.match(describe({ ...hass, entities: { [lone.entity_id]: lone } }, {}).problem, /No SkyLuma location/);
});

test("zero is shown as a value of the air", () => {
  const { air } = pick(describe(home({ one: { [RECOMMENDATION]: { attributes: { indoor_pm25: 0, outdoor_pm25: 0 } } } }), {}), RECOMMENDATION);
  assert.deepEqual(air.map(({ value }) => value), ["0", "0"]);
});

test("of several locations none is taken without being asked", () => {
  const hass = home({ one: {}, two: {} });
  assert.match(describe(hass, {}).problem, /several/);
  assert.equal(describe(hass, { device_id: "two" }).place, "two");
});

test("a location that is gone is not replaced by the one that is left", () => {
  assert.match(describe(home(), { device_id: "gone" }).problem, /was not found.*disabled or removed/);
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
  assert.deepEqual([view.feedback, view.sensors], [null, null]);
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

const waiting = (indoor_sensor_problem, feedback = "no_recommendation") => ({
  [RECOMMENDATION]: { state: "insufficient_data", attributes: { indoor_sensor_problem, indoor_pm25: null, indoor_pm25_status: "missing", summary: "Same words" } },
  feedback_status: { state: feedback, attributes: { ratings: 1 } },
});

test("a sensor that was never chosen is to be chosen, any other to be checked", () => {
  const problems = Object.keys(WORDS.sensor[RECOMMENDATION].state_attributes.indoor_sensor_problem.state);
  assert.ok(problems.includes("not_configured") && problems.includes("too_old"));
  for (const problem of problems) {
    const hass = home({ one: waiting(problem) });
    const text = problem === "not_configured" ? "Choose a sensor" : "Check indoor sensors";
    assert.equal(describe(hass, {}).sensors, text, problem);
    assert.equal(describe({ ...hass, user: { is_admin: false } }, {}).sensors, null);
  }
});

/* ---------- The outdoor air, with and without an indoor sensor ---------- */

const CONDITIONS = "ventilation_conditions";
const outdoors = (state = "favourable", attributes = {}) => ({
  [CONDITIONS]: {
    state,
    attributes: {
      summary: "Good outdoor air · Until 19:00",
      explanation: "This is about the outdoor air only.",
      today_summary: "Favourable until 19:00",
      tomorrow_summary: "Less favourable 14:00–16:00 · 8 °C, below 12 °C minimum",
      ...attributes,
    },
  },
});

test("without a sensor the outdoor air is shown in place of the advice, and never as one", () => {
  const hass = home({ one: { ...waiting("not_configured"), ...outdoors() } });
  const view = describe(hass, {});
  const item = pick(view, RECOMMENDATION);
  assert.deepEqual([item.name, item.said, item.icon, item.air], ["Ventilation conditions", "Favourable", "windy", null]);
  assert.equal(view.advice.length, 3);
  assert.equal(view.sensors, null);
  for (const style of styles) {
    const html = render(view, style);
    const closed = text(html.split('class="more"')[0]);
    assert.match(closed, /Ventilation conditions : Favourable Good outdoor air · Until 19:00/);
    assert.doesNotMatch(text(html), /Not enough data|Ventilate now|Insufficient/);
    // Choosing a sensor is offered once, among the details.
    assert.equal(html.match(/data-key="sensors"/g).length, 1);
    assert.ok(html.indexOf('data-key="sensors"') > html.indexOf('id="more-ventilation_recommendation"'));
    assert.match(text(html), /lets SkyLuma say when your rooms need ventilating/);
  }
});

test("every state of the outdoor air has its colour, and none the open window", () => {
  const looks = Object.keys(WORDS.sensor[CONDITIONS].state).concat("unknown").map((state) => {
    const item = pick(describe(home({ one: { ...waiting("not_configured"), ...outdoors(state) } }), {}), RECOMMENDATION);
    assert.notEqual(item.icon, "windowOpen");
    return [state, item.said, item.color, item.icon];
  });
  assert.deepEqual(looks, [
    ["favourable", "Favourable", "#2e9e4f", "windy"],
    ["less_favourable", "Less favourable", "#d98200", "windy"],
    ["unfavourable", "Unfavourable", "#db4437", "windy"],
    ["unknown", "Not enough data", "#808080", "help"],
  ]);
});

test("only an administrator is asked to choose a sensor", () => {
  const hass = { ...home({ one: { ...waiting("not_configured"), ...outdoors() } }), user: { is_admin: false } };
  assert.doesNotMatch(render(describe(hass, {}), "compact"), /data-key="sensors"|lets SkyLuma say/);
});

test("with a sensor, also a silent one, the advice stays and the outdoor air is among its details", () => {
  for (const changes of [{}, waiting("unavailable"), waiting("too_old"), waiting("entity_removed"), waiting(null)]) {
    const plain = describe(home({ one: changes }), {});
    const view = describe(home({ one: { ...changes, ...outdoors() } }), {});
    const { outlook, ...item } = pick(view, RECOMMENDATION);
    assert.deepEqual(item, pick(plain, RECOMMENDATION));
    assert.deepEqual({ ...view, advice: null }, { ...plain, advice: null });
    assert.deepEqual(outlook.map(({ label }) => label), ["Today", "Tomorrow"]);
    for (const style of styles) {
      const [closed, opened] = render(view, style).split('id="more-ventilation_recommendation"');
      assert.doesNotMatch(closed, /19:00/);
      assert.match(text(opened), /Forecast of the outdoor air alone.*Today : Favourable until 19:00.*Tomorrow : Less favourable/);
    }
  }
});

const storm = (state = "unfavourable") =>
  outdoors(state, {
    summary: "Thunder this hour",
    explanation: "Outdoor conditions are unfavourable for ventilating this hour: thunderstorm forecast.",
    today_summary: null,
    tomorrow_summary: null,
  });

test("the advice to ventilate never stands alone while the outdoor air is not favourable", () => {
  for (const [state, said, color] of [["unfavourable", "Unfavourable", "#db4437"], ["less_favourable", "Less favourable", "#d98200"]]) {
    const plain = pick(describe(home(), {}), RECOMMENDATION);
    const view = describe(home({ one: storm(state) }), {});
    const { caution, outlook, ...item } = pick(view, RECOMMENDATION);
    // The advice itself is the integration's. Only its green is gone.
    assert.deepEqual(item, { ...plain, color: "#d98200" });
    assert.notEqual(plain.color, item.color);
    assert.equal(caution.color, color);
    assert.deepEqual(outlook, []);
    assert.equal(view.feedback.text, "It was too cold");
    for (const style of styles) {
      const [closed, opened] = render(view, style).split('id="more-ventilation_recommendation"');
      assert.match(text(closed), new RegExp(`Ventilate briefly Outdoors now: ${said} · Thunder this hour High indoor PM2.5`));
      assert.match(text(opened), /goes by PM2.5, temperature and humidity only.*thunderstorm forecast/);
    }
  }
});

test("there is no warning beside a favourable or unknown outdoor air, or any other advice", () => {
  const quiet = (changes) => {
    const view = describe(home({ one: changes }), {});
    assert.equal(pick(view, RECOMMENDATION).caution, undefined);
    assert.doesNotMatch(render(view, "compact"), /Outdoors now|goes by PM2.5/);
  };
  for (const state of ["favourable", "unknown", "unavailable"]) quiet(storm(state));
  quiet({});
  for (const state of Object.keys(WORDS.sensor[RECOMMENDATION].state).filter((one) => one !== "ventilate")) {
    quiet({ [RECOMMENDATION]: { state }, ...storm() });
  }
});

test("the warning comes and goes on an open page", () => {
  const hass = home({ one: outdoors() });
  const card = place(hass);
  const said = () => text(card._view.html);
  assert.doesNotMatch(said(), /Outdoors now/);
  card.hass = change(hass, storm());
  assert.match(said(), /Outdoors now: Unfavourable · Thunder this hour/);
  card.hass = change(hass, outdoors());
  assert.doesNotMatch(said(), /Outdoors now/);
});

test("without times there is no word about the outdoor air", () => {
  const view = describe(home({ one: outdoors("unfavourable", { today_summary: null, tomorrow_summary: null }) }), {});
  assert.doesNotMatch(render(view, "compact"), /outdoor air alone/);
});

test("without the sensor for the outdoor air the card is as it was", () => {
  for (const one of [waiting("not_configured"), { ...waiting("not_configured"), ...outdoors("unavailable") }]) {
    const view = describe(home({ one }), {});
    assert.equal(pick(view, RECOMMENDATION).said, "Insufficient data");
    assert.equal(view.sensors, "Choose a sensor");
  }
});

test("the switch for ventilation covers the outdoor air", () => {
  const view = describe(home({ one: { ...waiting("not_configured"), ...outdoors() } }), { ventilation: false });
  assert.deepEqual(view.advice.map((item) => item.role), [LAUNDRY, RIDING]);
});

test("missing outdoor data is no question about indoor sensors", () => {
  assert.equal(describe(home({ one: waiting(null) }), {}).sensors, null);
});

test("a rating that still counts and the way to the sensors are offered together", () => {
  const actions = (hass, style) =>
    [...render(describe(hass, {}), style).matchAll(/class="action" data-key="(\w+)"/g)].map((one) => one[1]);
  for (const style of styles) {
    const hass = home({ one: waiting("unavailable", "previous") });
    assert.deepEqual(actions(hass, style), ["rate", "sensors"]);
    assert.deepEqual(actions({ ...hass, user: { is_admin: false } }, style), ["rate"]);
    const rated = home({ one: waiting("unavailable", "already_rated") });
    assert.deepEqual(actions(rated, style), ["sensors"]);
    assert.match(render(describe(rated, {}), style), /Already rated · 1\/3/);
    for (const state of ["expired", "limit_reached", "no_recommendation"]) {
      assert.deepEqual(actions(home({ one: waiting("unavailable", state) }), style), ["sensors"], state);
    }
  }
});

test("behaviour never depends on the words of a sentence", () => {
  const strange = { attributes: { summary: "No indoor PM2.5 sensor. Keep windows closed", explanation: "Too cold, unavailable" } };
  const plain = describe(home(), {});
  const view = describe(home({ one: { [RECOMMENDATION]: strange, [LAUNDRY]: strange } }), {});
  assert.deepEqual([view.feedback, view.sensors, view.offline], [plain.feedback, plain.sensors, plain.offline]);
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

test("the limits of the riding advice are always there", () => {
  for (const style of styles) {
    assert.match(render(describe(home(), {}), style), /the state of the road and official warnings are not known/);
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

test("a clock time and a number stay with the word they belong to", () => {
  const tied = (words) => {
    const view = describe(home({ one: { [LAUNDRY]: { attributes: { summary: words, explanation: words } } } }), {});
    return /<span class="reason">(.*?)<\/span><\/span>|<span class="reason">(.*?)<\/span>/s.exec(render(view, "tiles").split('data-key="laundry_drying"')[1])[0];
  };
  const html = tied("Dry, recent rain unchecked · Start by 20:00");
  assert.match(html, /Start by\u00a020:00/);
  assert.match(tied("Strong gusts · 68 km/h"), /68\u00a0km\/h/);
  assert.match(tied("High PM2.5 indoors"), /PM2\.5 indoors/);
});

test("a day is set apart from its times, and said only once when opened", () => {
  const view = describe(home({ one: { [LAUNDRY]: { state: "unfavourable" } } }), {});
  for (const style of styles) {
    const html = render(view, style, new Set([LAUNDRY]));
    assert.match(html, /<span class="when"><b>Today<span class="sr">: <\/span><\/b><span>/);
    assert.match(html, /\[aria-expanded="true"\] \.when|<li><b>Today/);
  }
  assert.match(SOURCE, /\[aria-expanded="true"\] \.when \{ display: none; \}/);
});

test("every field of the editor has a label", () => {
  const { schema, computeLabel } = Card.getConfigForm();
  assert.deepEqual(schema.map(({ name }) => name), ["device_id", "card_style", "ventilation", "laundry", "riding"]);
  assert.ok(schema.every((field) => computeLabel(field)));
});

/* ---------- Credits ---------- */

const WEATHER = "Weather data by Open-Meteo.com (CC BY 4.0)";
const AIR = "Air quality forecast from CAMS by Open-Meteo.com (CC BY 4.0)";
const BOTH_SHOWN = "Data by Open-Meteo.com, CC BY 4.0 · Air quality from Copernicus CAMS · Adapted by SkyLuma";
const attributed = (attribution, state = "favourable") => ({ state, attributes: { attribution } });
/** A location as it is from the start, with the sources each entity names. */
const sources = ({ weather = WEATHER, adapted = "" } = {}) => ({
  [LAUNDRY]: attributed(`${weather}${adapted}.`),
  [RIDING]: attributed(`${weather}${adapted}. ${AIR}${adapted}.`),
  outdoor_temperature: attributed(`${weather}${adapted}.`, "18"),
  outdoor_pm25: attributed(`Air quality, UV and pollen forecast from CAMS by Open-Meteo.com (CC BY 4.0)${adapted}.`, "8"),
  wind_speed: attributed(`${weather}${adapted}.`, "4"),
  [RECOMMENDATION]: { attributes: { outdoor_temperature: 18 } },
});
const without = (all, ...roles) => ({ ...all, ...Object.fromEntries(roles.map((role) => [role, null])) });
function credit(changes, config = {}) {
  const view = describe(home({ one: changes }), config);
  const footers = styles.map((style) => /<div class="credits">(.*?)<\/div>/s.exec(render(view, style))?.[1] ?? "");
  assert.equal(footers[0], footers[1]);
  return { html: footers[0], said: plain(footers[0]) };
}
const plain = (html) => text(html).replace(/ ([,.])/g, "$1").trim();

test("the credit names each source once and links to it and to the licence", () => {
  for (const adapted of ["", ", adapted by SkyLuma"]) {
    const { html, said } = credit(sources({ adapted }));
    assert.equal(said, BOTH_SHOWN);
    for (const link of ["https://open-meteo.com/", "https://atmosphere.copernicus.eu/", "https://creativecommons.org/licenses/by/4.0/"]) {
      assert.equal(html.split(`href="${link}"`).length, 2, link);
    }
  }
});

test("disabling entities takes no credit away from what is still shown", () => {
  const all = sources();
  for (const gone of [[RIDING], [RIDING, "outdoor_pm25"], [RIDING, LAUNDRY, "outdoor_temperature"], [RIDING, LAUNDRY, "outdoor_pm25", "outdoor_temperature"]]) {
    assert.equal(credit(without(all, ...gone)).said, BOTH_SHOWN, String(gone));
  }
  assert.equal(credit(all, { laundry: false, riding: false }).said, BOTH_SHOWN);
});

test("without any entity that names a source both possible ones are named", () => {
  const { said } = credit(without(sources(), RIDING, LAUNDRY, "outdoor_pm25", "outdoor_temperature", "wind_speed"));
  assert.equal(said, "Weather data by Open-Meteo.com or OpenWeather · Air quality from Copernicus CAMS by Open-Meteo.com, CC BY 4.0 · Adapted by SkyLuma");
});

test("only what the card shows is credited", () => {
  assert.equal(credit(sources(), { ventilation: false, riding: false }).said, "Weather data by Open-Meteo.com, CC BY 4.0 · Adapted by SkyLuma");
  const noWeather = { attributes: { outdoor_temperature: null } };
  const down = Object.fromEntries([LAUNDRY, RIDING].map((role) => [role, { state: "unknown", attributes: { attribution: null } }]));
  const air = "Air quality from Copernicus CAMS by Open-Meteo.com, CC BY 4.0 · Adapted by SkyLuma";
  assert.equal(credit({ [RECOMMENDATION]: noWeather, ...down }).said, air);
});

const OPEN_WEATHER = "Weather data by OpenWeather, provided through SkyLuma";
const CAMS_AIR = "Air quality from Copernicus CAMS by Open-Meteo.com, CC BY 4.0";
const OPEN_WEATHER_SHOWN = `Weather data provided by OpenWeather, ODbL · ${CAMS_AIR} · Adapted by SkyLuma`;
const from = (weather_provider, all = sources()) => ({
  ...all,
  [RECOMMENDATION]: { attributes: { ...all[RECOMMENDATION]?.attributes, weather_provider } },
});
const LOGO = /<img[^>]*src="\/skyluma_card\/openweather-logo(-negative)?\.png"[^>]*>/g;

test("weather from another provider is not credited to Open-Meteo", () => {
  const all = sources({ weather: OPEN_WEATHER });
  // By the provider itself, and by the sentences where that is not told.
  for (const changes of [all, from("openweather", all), from("openweather")]) {
    const { html, said } = credit(changes);
    assert.equal(said, OPEN_WEATHER_SHOWN);
    assert.equal(html.match(LOGO).length, 1);
    for (const link of ["https://openweathermap.org/", "https://opendatacommons.org/licenses/odbl/"]) {
      assert.equal(html.split(`href="${link}"`).length, 2, link);
    }
  }
  const other = `Weather data provided through SkyLuma · ${CAMS_AIR} · Adapted by SkyLuma`;
  assert.equal(credit(sources({ weather: "Weather data provided through SkyLuma" })).said, other);
  assert.equal(credit(from("a-new-one")).said, other);
  // A source that is added later is shown in the integration's own words.
  assert.equal(credit(sources({ weather: "Weather data by <New>" })).said, `Weather data by &lt;New&gt;. · ${CAMS_AIR} · Adapted by SkyLuma`);
});

test("the provider is known whichever entities are disabled", () => {
  const roles = [RIDING, LAUNDRY, "outdoor_pm25", "outdoor_temperature", "wind_speed"];
  for (let mask = 0; mask < 2 ** roles.length; mask += 1) {
    const gone = roles.filter((_, at) => mask & (2 ** at));
    assert.equal(credit(without(from("openmeteo"), ...gone)).said, BOTH_SHOWN, String(gone));
    const open = credit(without(from("openweather", sources({ weather: OPEN_WEATHER })), ...gone));
    assert.equal(open.said, OPEN_WEATHER_SHOWN, String(gone));
  }
  const weather = sources({ weather: OPEN_WEATHER });
  assert.equal(credit(without(weather, RECOMMENDATION)).said, OPEN_WEATHER_SHOWN);
  assert.equal(credit(without(weather, RECOMMENDATION, RIDING)).said, "Weather data provided by OpenWeather, ODbL · Adapted by SkyLuma");
});

test("weather that has expired is not credited, and is again once it returns", () => {
  const air = `${CAMS_AIR} · Adapted by SkyLuma`;
  const down = { state: "unknown", attributes: { attribution: null } };
  const gone = { [LAUNDRY]: down, [RIDING]: down, outdoor_temperature: { ...down, state: "unavailable" }, wind_speed: { ...down, state: "unavailable" } };
  const temperature = { outdoor_temperature: null, outdoor_temperature_status: "stale", outdoor_pm25: 8.5, outdoor_pm25_status: "fresh" };
  const expired = { ...sources(), ...gone, [RECOMMENDATION]: { state: "insufficient_data", attributes: { ...temperature, weather_provider: null } } };
  for (const changes of [expired, without(expired, LAUNDRY, RIDING, "outdoor_temperature", "wind_speed")]) {
    const { html, said } = credit(changes);
    assert.equal(said, air);
    assert.doesNotMatch(html, /openweather|<img/i);
  }
  // An older integration does not tell the provider: both possible ones stay named.
  const { weather_provider, ...older } = expired[RECOMMENDATION].attributes;
  const legacy = { ...expired, [RECOMMENDATION]: { state: "insufficient_data", attributes: older } };
  assert.equal(credit(legacy).said, `Weather data by Open-Meteo.com or OpenWeather · ${air}`);

  for (const card_style of styles) {
    const card = place(home({ one: expired }), { card_style });
    const said = () => plain(/<div class="credits">(.*?)<\/div>/s.exec(card._view.html)[1]);
    assert.equal(said(), air);
    for (const [provider, weather, shown] of [["openweather", OPEN_WEATHER, OPEN_WEATHER_SHOWN], ["openmeteo", WEATHER, BOTH_SHOWN]]) {
      card.hass = home({ one: from(provider, sources({ weather })) });
      assert.equal(said(), shown);
      card.hass = home({ one: expired });
      assert.equal(said(), air);
    }
  }
});

test("the logo is there for OpenWeather alone, in the ink of the theme", () => {
  assert.doesNotMatch(credit(from("openmeteo")).html, /openweather/i);
  const hass = home({ one: from("openweather") });
  const drawn = (darkMode) => render(describe({ ...hass, themes: { darkMode } }, {}), "tiles").match(LOGO).join();
  assert.match(drawn(false), /openweather-logo\.png/);
  assert.match(drawn(true), /openweather-logo-negative\.png/);
  for (const name of ["openweather-logo.png", "openweather-logo-negative.png"]) {
    assert.ok(readFileSync(new URL(`www/${name}`, COMPONENT)).length);
  }
});

test("a change of the provider or of the theme changes the credit at once", () => {
  const hass = home({ one: from("openmeteo") });
  const card = place(hass);
  assert.doesNotMatch(card._view.html, LOGO);
  const later = { ...hass, states: { ...hass.states, ...home({ one: from("openweather") }).states } };
  card.hass = later;
  assert.match(card._view.html, /openweather-logo\.png/);
  card.hass = { ...later, themes: { darkMode: true } };
  assert.match(card._view.html, /openweather-logo-negative\.png/);
});

/* ---------- The element ---------- */

function place(hass, config = {}) {
  const card = new Card();
  card.setConfig(config);
  card.hass = hass;
  return card;
}
/** The element of the card with this in its `data-` attributes. */
const part = (card, wanted) =>
  card._view.all.find(({ dataset }) => Object.entries(wanted).every(([name, value]) => dataset[name] === value));
/** A press that begins on one element and ends, as a browser tells it, on another. */
const press = (card, wanted, during = () => {}) => {
  card._view.listeners.pointerdown?.({ target: part(card, wanted) });
  during();
  card._view.listeners.click({ target: part(card, wanted), detail: 1 });
};
const focused = (card) => card.shadowRoot.activeElement?.dataset.key;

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
  const drawn = drawings;
  const [button, more] = [part(card, { key: LAUNDRY }), card._view.querySelector(`#more-${LAUNDRY}`)];
  press(card, { toggle: LAUNDRY });
  assert.deepEqual([button.getAttribute("aria-expanded"), more.hidden], ["true", false]);
  press(card, { toggle: LAUNDRY });
  assert.deepEqual([button.getAttribute("aria-expanded"), more.hidden], ["false", true]);
  assert.equal(drawings, drawn);
});

test("two cards do not share anything", () => {
  const hass = home({ one: {}, two: {} });
  const [a, b] = [place(hass, { device_id: "one" }), place(hass, { device_id: "two", card_style: "tiles" })];
  press(a, { toggle: LAUNDRY });
  for (const card of [a, b]) card.setConfig({ ...card._config, riding: false });
  assert.match(a._view.html, /aria-expanded="true"/);
  assert.doesNotMatch(b._view.html, /aria-expanded="true"/);
  assert.match(b._view.html, /two/);
});

test("the card is drawn again only when something it shows has changed", () => {
  const hass = home();
  const card = place(hass);
  const drawn = drawings;
  card.hass = { ...hass, states: { ...hass.states, "sensor.other": { state: "5" } } };
  assert.equal(drawings, drawn);
  card.hass = change(hass, { [LAUNDRY]: { state: "unfavourable" } });
  assert.equal(drawings, drawn + 1);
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
  part(card, { key: "rate" }).focus();
  const entity = describe(hass, {}).feedback.press;
  press(card, { press: entity });
  press(card, { press: entity });
  assert.match(card._view.html, /data-key="rate"[^>]*aria-disabled="true"/);
  await new Promise(setImmediate);
  assert.deepEqual(hass.calls, [["skyluma", "rate_too_cold", { entity_id: entity, recommended_at: BEGAN }]]);
  card.hass = change(hass, { feedback_status: { state: "already_rated", attributes: { ratings: 1 } } });
  assert.equal(card.shadowRoot.getElementById("said").textContent, "Already rated · 1/3");
  await new Promise(setImmediate);
  assert.equal(focused(card), RECOMMENDATION);
  assert.deepEqual(card._view.focusOptions, { preventScroll: true });
});

const value = (hass, pm25) => change(hass, { [RECOMMENDATION]: { attributes: { indoor_pm25: pm25 } } });

test("a new value leaves the focus and every element where they are", async () => {
  for (const card_style of styles) {
    const hass = home();
    const card = place(hass, { card_style });
    part(card, { key: LAUNDRY }).focus({ by: "the user" });
    const elements = card._view.all.filter((node) => node.nodeType === 1);
    for (const pm25 of [39, 41]) {
      card.hass = value(hass, pm25);
      assert.match(card._view.html, new RegExp(`class="value">${pm25}<`));
    }
    await new Promise(setImmediate);
    assert.equal(focused(card), LAUNDRY);
    assert.deepEqual(card._view.focusOptions, { by: "the user" });
    assert.deepEqual(card._view.all.filter((node) => node.nodeType === 1), elements);
  }
});

test("what is shown after any change is what a new card shows", () => {
  const hass = home();
  const later = [
    value(hass, 39),
    change(hass, { feedback_status: { state: "previous" }, [RECOMMENDATION]: { state: "no_action_needed" } }),
    change(hass, { feedback_status: { state: "already_rated", attributes: { ratings: 1 } }, [LAUNDRY]: { state: "unknown" } }),
    change(hass, { [RECOMMENDATION]: { state: "insufficient_data", attributes: { indoor_sensor_problem: "too_old", indoor_pm25: null } } }),
    { ...hass, states: {} },
    home({ one: from("openweather") }),
    hass,
  ];
  for (const card_style of styles) {
    const card = place(hass, { card_style });
    for (const next of later) {
      card.hass = next;
      assert.equal(card._view.html, place(next, { card_style })._view.html);
    }
    for (const config of [{ riding: false }, { ventilation: false }, { card_style: "tiles" }, {}, { laundry: false }]) {
      card.setConfig(config);
      assert.equal(card._view.html, place(hass, config)._view.html);
    }
  }
});

test("a press is not lost when a value arrives in the middle of it", async () => {
  for (const card_style of styles) {
    const hass = home();
    const card = place(hass, { card_style });
    const button = part(card, { key: "rate" });
    press(card, { key: "rate" }, () => {
      for (const pm25 of [39, 41]) card.hass = value(hass, pm25);
      card.hass = change(hass, { feedback_status: { state: "previous" } });
    });
    assert.equal(part(card, { key: "rate" }), button);
    await new Promise(setImmediate);
    assert.equal(hass.calls.length, 1);
  }
});

test("a press never rates a recommendation that began in the middle of it", async () => {
  const hass = home();
  const card = place(hass);
  const button = part(card, { key: "rate" });
  const another = change(hass, { feedback_status: { attributes: { recommended_at: "2026-12-28T11:00:00+00:00" } } });
  press(card, { key: "rate" }, () => (card.hass = another));
  // The one that was held is gone, so that a key let go does nothing either.
  assert.notEqual(part(card, { key: "rate" }), button);
  await new Promise(setImmediate);
  assert.equal(hass.calls.length, 0);
  press(card, { key: "rate" });
  await new Promise(setImmediate);
  assert.equal(hass.calls.length, 1);
});

test("a click without a pointer, as by a screen reader, is a press", async () => {
  const hass = home();
  const card = place(hass);
  // An earlier touch that became a scroll ends without a click.
  card._view.listeners.pointerdown?.({ target: part(card, { key: "rate" }) });
  card.hass = change(hass, { feedback_status: { attributes: { recommended_at: "2026-12-28T11:00:00+00:00" } } });
  card._view.listeners.click({ target: part(card, { key: "rate" }), detail: 0 });
  await new Promise(setImmediate);
  assert.equal(hass.calls.length, 1);

  const other = home();
  place(other)._view.listeners.click({ target: part(place(other), { key: "rate" }), detail: 1 });
  await new Promise(setImmediate);
  assert.equal(other.calls.length, 1);
});

/** A card whose feedback button has the focus when another recommendation begins. */
async function replaced(during = () => {}) {
  const hass = home();
  const card = place(hass);
  part(card, { key: "rate" }).focus();
  const began = (at) => change(hass, { feedback_status: { attributes: { recommended_at: at } } });
  card.hass = began("2026-12-28T11:00:00+00:00");
  during(card, began);
  await new Promise(setImmediate);
  return card;
}

test("a button that is replaced gives the focus to the new one without scrolling to it", async () => {
  const card = await replaced();
  assert.equal(focused(card), "rate");
  assert.deepEqual(card._view.focusOptions, { preventScroll: true });
});

test("a button that is replaced never takes the focus from something else", async () => {
  try {
    const card = await replaced(() => (document.activeElement = { id: "another control" }));
    assert.equal(focused(card), undefined);
  } finally {
    document.activeElement = document.body;
  }
});

test("of two replaced in a row the last one gives the focus back", async () => {
  const card = await replaced((drawn, began) => (drawn.hass = began("2026-12-28T12:00:00+00:00")));
  assert.equal(focused(card), "rate");
  assert.equal(card._focus, undefined);
});

test("everything that can have the focus has a name to find it again", () => {
  const html = render(describe(home({ one: from("openweather") }), {}), "compact", new Set(Object.keys(ADVICE)));
  for (const [tag] of html.matchAll(/<(?:a|button) [^>]*>/g)) assert.match(tag, /data-key="[^"]+"/);
});

test("a card that has nothing yet says so, and one set to show nothing says that", () => {
  const hass = home();
  const waits = /not there yet/;
  // After a restart the entities are known before they have a state.
  assert.match(describe({ ...hass, states: {} }, {}).problem, waits);
  for (const missing of ["entities", "devices"]) {
    for (const nothing of [null, undefined]) {
      const early = { ...hass, [missing]: nothing };
      assert.match(describe(early, { device_id: "one" }).problem, waits);
      const card = place(early);
      assert.match(card._view.html, waits);
      card.hass = hass;
      assert.doesNotMatch(card._view.html, waits);
      assert.match(card._view.html, /one/);
      assert.doesNotThrow(() => Card.getStubConfig(early));
    }
  }
  const none = { ventilation: false, laundry: false, riding: false };
  assert.match(describe({ ...hass, states: {} }, none).problem, /Nothing to show/);
  const disabled = home({ one: without({}, RECOMMENDATION, LAUNDRY, RIDING) });
  assert.match(describe(disabled, {}).problem, /Nothing to show/);
});

test("a long name wraps in both styles", () => {
  assert.match(SOURCE, /\.place \{ overflow-wrap: anywhere; \}/);
});

test("a rating that is refused can be given again and is not confirmed", async () => {
  const hass = { ...home(), callService: () => Promise.reject(new Error("refused")) };
  const card = place(hass);
  press(card, { press: describe(hass, {}).feedback.press });
  await new Promise(setImmediate);
  assert.match(card._view.html, /data-key="rate"[^>]*aria-disabled="false"/);
  assert.equal(card.shadowRoot.getElementById("said").textContent, "");
});

test("a rating that is refused is never sent in another way", async () => {
  const calls = [];
  const hass = { ...home(), callService: (...call) => (calls.push(call), Promise.reject(new Error("refused"))) };
  press(place(hass), { key: "rate" });
  await new Promise(setImmediate);
  assert.deepEqual(calls.map(([domain, action]) => `${domain}.${action}`), ["skyluma.rate_too_cold"]);
});

test("an earlier touch never costs a later click without a beginning", async () => {
  const later = "2026-12-28T11:00:00+00:00";
  const click = (card) => card._view.listeners.click({ target: part(card, { key: "rate" }), detail: 1 });
  const touch = (card, type, wanted = { key: "rate" }) => card._view.listeners[type]?.({ target: part(card, wanted) });
  const ways = {
    "that rated": (card) => (touch(card, "pointerdown"), click(card)),
    "that was refused": (card) => {
      touch(card, "pointerdown");
      card.hass = change(card._hass, { feedback_status: { attributes: { recommended_at: "2026-12-28T10:30:00+00:00" } } });
      click(card);
    },
    "that opened an advice": (card) => press(card, { toggle: LAUNDRY }),
    "that ended beside a button": (card) => {
      touch(card, "pointerdown");
      card._view.listeners.click({ target: card._view.firstChild, detail: 1 });
    },
    "that became a scroll": (card) => (touch(card, "pointerdown"), touch(card, "pointercancel")),
  };
  for (const [way, earlier] of Object.entries(ways)) {
    const hass = home();
    const card = place(hass);
    earlier(card);
    await new Promise(setImmediate);
    hass.calls.length = 0;
    card.hass = change(hass, { feedback_status: { attributes: { recommended_at: later } } });
    click(card);
    await new Promise(setImmediate);
    assert.deepEqual(hass.calls.map(([, , data]) => data.recommended_at), [later], way);
  }
});

test("the name of the location can be left out, and is there otherwise", () => {
  for (const style of styles) {
    assert.match(render(describe(home(), {}), style), /class="place">one</);
    assert.doesNotMatch(render(describe(home(), { show_name: false }), style), /class="place"/);
  }
  assert.throws(() => checkConfig({ show_name: "no" }), /show_name/);
});

/* ---------- The ready-made dashboard ---------- */

const NATIVE = {
  european_aqi: { state: "24", attributes: {} },
  outdoor_pm10: { state: "15", attributes: {} },
  uv_index: { state: "4.2", attributes: {} },
};
const NO_ADVICE = { [RECOMMENDATION]: null, [LAUNDRY]: null, [RIDING]: null };

/** Locations with the entities the native cards need; `weather: false` leaves that one out. */
function house(places = { one: {} }) {
  const hass = home(
    Object.fromEntries(Object.entries(places).map(([place, { weather, ...changes }]) => [place, { ...NATIVE, ...changes }])),
  );
  Object.entries(places).forEach(([place, { weather }], at) => {
    hass.devices[place].created_at = 100 - at;
    // It has the name of the device, and so no translation key.
    const entity_id = `weather.called_${place}`;
    if (weather !== false) hass.entities[entity_id] = { entity_id, platform: "skyluma", device_id: place, translation_key: undefined };
  });
  return hass;
}
const Strategy = defined.get("ll-strategy-dashboard-skyluma");
const sectionsOf = (hass, config = {}) => buildDashboard(hass, config).views[0].sections;
/** The cards that are there while every source answers. */
const answered = (section) => section.cards.filter(({ visibility = [] }) => !visibility.some((one) => one.state === "unavailable"));
const cardsOf = (section) => answered(section).map((card) => card.type);
const tilesOf = (section) => answered(section).filter((card) => card.type === "tile");
const nativeEntities = (sections) => sections.flatMap((section) => section.cards.map((card) => card.entity)).filter(Boolean);

test("Home Assistant is told of the dashboard once", () => {
  const [entry, ...more] = window.customStrategies;
  assert.deepEqual([entry.type, entry.strategyType, entry.name, more.length], ["skyluma", "dashboard", "SkyLuma", 0]);
  assert.equal(Strategy.configRequired, true);
  assert.equal(Strategy.getCreateSuggestions().title, "SkyLuma");
});

test("a location has a heading, the advice, the weather and the air", () => {
  const [heading, advice, weather, air, ...more] = sectionsOf(house());
  assert.equal(more.length, 0);
  assert.equal(heading.cards[0].heading, "one");
  assert.deepEqual(advice.cards, [
    { type: "custom:skyluma-card", device_id: "one", card_style: "compact", show_name: false },
  ]);
  // The last one credits the air while riding, which holds that credit, has no result.
  assert.deepEqual(cardsOf(weather), ["weather-forecast", "weather-forecast", "tile", "tile", "tile", "markdown"]);
  assert.deepEqual(cardsOf(air), ["tile", "tile", "tile", "markdown"]);
});

test("the air is shown once at every width", () => {
  const [, , weather, air] = sectionsOf(house());
  for (const columns of [1, 2, 3]) {
    const seen = ({ visibility = [] }) =>
      visibility.every(({ condition, min = 0, max = 9 }) => condition !== "view_columns" || (columns >= min && columns <= max));
    const tiles = [weather, air].filter(seen).flatMap(tilesOf).filter(seen);
    assert.equal(new Set(tiles.map((card) => card.entity)).size, 3);
    assert.equal(tiles.length, 3);
  }
});

test("the style is that of the configuration, and an unknown one is refused", async () => {
  for (const style of styles) assert.equal(sectionsOf(house(), { card_style: style })[1].cards[0].card_style, style);
  await assert.rejects(Strategy.generate({ type: "custom:skyluma", card_style: "round" }, house()), /card_style/);
});

test("every location holds only its own entities", () => {
  const hass = house({ one: {}, two: {}, three: {} });
  const sections = sectionsOf(hass);
  const starts = sections.flatMap((section, at) => (section.cards[0].type === "heading" ? [at] : []));
  // In the order they were set up: `house` gives the last one the earliest date.
  assert.deepEqual(starts.map((at) => sections[at].cards[0].heading), ["three", "two", "one"]);
  starts.forEach((at, index) => {
    const place = sections[at].cards[0].heading;
    const own = sections.slice(at, starts[index + 1]);
    assert.equal(own[1].cards[0].device_id, place);
    for (const id of nativeEntities(own)) assert.equal(hass.entities[id].device_id, place);
    assert.equal(sections[at].column_span, 3);
  });
});

test("a new name changes the heading and not the order", () => {
  const hass = house({ one: {}, two: {} });
  hass.devices.one.name_by_user = "AAA";
  assert.deepEqual(
    sectionsOf(hass).filter((section) => section.cards[0].type === "heading").map((section) => section.cards[0].heading),
    ["two", "AAA"],
  );
});

test("what is disabled leaves no empty section and no card without an entity", () => {
  const no_air = { european_aqi: null, outdoor_pm10: null, uv_index: null };
  const cases = [
    [{ weather: false }, ["custom:skyluma-card", "tile", "markdown"]],
    [{ weather: false, [RIDING]: null, [RECOMMENDATION]: null }, ["custom:skyluma-card", "tile", "markdown"]],
    [no_air, ["custom:skyluma-card", "weather-forecast"]],
    [{ weather: false, ...no_air }, ["custom:skyluma-card"]],
    [NO_ADVICE, ["weather-forecast", "tile", "markdown"]],
    // It says why there is nothing.
    [{ weather: false, ...no_air, ...NO_ADVICE }, ["markdown"]],
  ];
  for (const [changes, types] of cases) {
    const hass = house({ one: changes });
    const sections = sectionsOf(hass);
    assert.deepEqual([...new Set(sections.slice(1).flatMap(cardsOf))], types);
    for (const section of sections) assert.ok(section.cards.length);
    for (const id of nativeEntities(sections)) assert.ok(hass.entities[id]);
  }
});

test("the US index is there once it is enabled", () => {
  const hass = house({ one: { us_aqi: { state: "40", attributes: {} } } });
  assert.equal(tilesOf(sectionsOf(hass)[3]).length, 4);
});

test("without a location the dashboard says so", () => {
  const [section] = sectionsOf(home({}));
  assert.deepEqual(section.cards, [{ type: "custom:skyluma-card" }]);
});

test("the dashboard is written anew only when it would be another one", async () => {
  const config = { type: "custom:skyluma" };
  const hass = house({ one: {}, two: {} });
  // Not generated yet: the page shows Home Assistant's error, because this file came late.
  assert.equal(Strategy.shouldRegenerate(config, hass, hass), true);
  await Strategy.generate(config, hass);
  const again = (changed) => Strategy.shouldRegenerate(config, hass, { ...hass, ...changed });
  assert.equal(again({ states: {} }), false);
  assert.equal(again({ entities: { ...hass.entities, "light.new": { entity_id: "light.new", platform: "hue" } } }), false);
  assert.equal(again({ devices: { ...hass.devices, one: { ...hass.devices.one, name_by_user: "Cabin" } } }), true);
  assert.equal(again({ entities: house({ one: {} }).entities }), true);
  const renamed = Object.fromEntries(
    Object.entries(hass.entities).map(([id, entry]) => [id, id === "weather.called_one" ? { ...entry, entity_id: "weather.mine" } : entry]),
  );
  assert.equal(again({ entities: renamed }), true);
  // The cards choose their words themselves; the credit and a sentence on the page are its own.
  assert.equal(again({ language: "cs" }), false);
  assert.equal(again({ language: "el" }), true);
  // Another theme changes nothing here. With a logo it does: see below.
  for (const darkMode of [true, false]) assert.equal(again({ themes: { darkMode } }), false);
  const nobody = { ...limited(hass, () => false), language: "en" };
  await Strategy.generate(config, nobody);
  assert.equal(Strategy.shouldRegenerate(config, nobody, { ...nobody, language: "cs" }), false);
  assert.equal(Strategy.shouldRegenerate(config, nobody, { ...nobody, language: "el" }), true);
});

test("the tiles show what the integration has", () => {
  const hass = house({ one: { us_aqi: { state: "40", attributes: {} } } });
  for (const { entity, state_content: content } of tilesOf(sectionsOf(hass)[3])) {
    const words = WORDS.sensor[hass.entities[entity].translation_key];
    assert.ok(words);
    if (content !== "state") assert.ok(words.state_attributes.category.state);
  }
});

/* ---------- The settings of the dashboard ---------- */

const OPTIONS = Object.values(ADVICE).map(({ option }) => option);
/** All eight combinations, as the configuration that is stored. */
const COMBINATIONS = [...Array(8).keys()].map((bits) =>
  Object.fromEntries(OPTIONS.flatMap((option, at) => (bits & (1 << at) ? [[option, false]] : []))),
);
const asksAdvice = ({ visibility = [] }) => visibility.some(({ condition }) => condition === "template");
const PM25 = { outdoor_pm25: { state: "8.5", attributes: {} } };
const roleOf = (hass, id) => hass.entities[id].translation_key ?? "weather";
const creditOf = (sections) => sections.flatMap((section) => section.cards).find((card) => card.type === "markdown")?.content ?? "";

test("each advice can be hidden, in every combination, style and location", () => {
  const hass = house({ one: PM25, two: PM25 });
  const before = JSON.stringify(hass);
  for (const card_style of styles) {
    for (const hidden of COMBINATIONS) {
      const sections = sectionsOf(hass, { card_style, ...hidden });
      const cards = sections.flatMap((section) => section.cards);
      const own = cards.filter((card) => card.type === "custom:skyluma-card");
      const none = Object.keys(hidden).length === 3;
      assert.equal(own.length, none ? 0 : 2);
      for (const card of own) {
        assert.equal(card.card_style, card_style);
        assert.deepEqual(Object.fromEntries(OPTIONS.filter((one) => one in card).map((one) => [one, card[one]])), hidden);
        const view = describe(hass, card);
        assert.deepEqual(view.advice.map(({ role }) => ADVICE[role].option), OPTIONS.filter((one) => !(one in hidden)));
        // What belongs to the ventilation advice goes with it.
        assert.equal(Boolean(view.feedback), !("ventilation" in hidden));
        if ("ventilation" in hidden) assert.equal(view.sensors, null);
      }
      // The weather and the air stay, and PM2.5 waits for the advice not to have it.
      const tiles = new Set(cards.filter((card) => card.type === "tile").map((card) => roleOf(hass, card.entity)));
      const pm25 = cards.filter((card) => card.type === "tile" && roleOf(hass, card.entity) === "outdoor_pm25");
      assert.equal(pm25.length, 4);
      for (const card of pm25) assert.equal(asksAdvice(card), !("ventilation" in hidden));
      for (const role of ["european_aqi", "outdoor_pm10", "uv_index"]) assert.ok(tiles.has(role));
      assert.equal(cards.filter((card) => card.type === "weather-forecast").length, 4);
      for (const section of sections) assert.ok(section.cards.length);
    }
  }
  assert.equal(JSON.stringify(hass), before);
  assert.deepEqual(hass.calls, []);
});

test("a dashboard without these settings is as before", () => {
  const all = { ventilation: true, laundry: true, riding: true };
  assert.deepEqual(sectionsOf(house(), all), sectionsOf(house()));
  assert.deepEqual(sectionsOf(house())[1].cards, [
    { type: "custom:skyluma-card", device_id: "one", card_style: "compact", show_name: false },
  ]);
  assert.throws(() => sectionsOf(house(), { laundry: "no" }), /laundry must be true or false/);
});

test("two dashboards do not share their settings", async () => {
  const hass = house({ one: PM25 });
  const [first, second] = [{ laundry: false }, { card_style: "tiles", ventilation: false }];
  const [one, two] = [await Strategy.generate(first, hass), await Strategy.generate(second, hass)];
  assert.deepEqual(await Strategy.generate(first, hass), one);
  assert.equal(one.views[0].sections[1].cards[0].ventilation, undefined);
  assert.equal(two.views[0].sections[1].cards[0].laundry, undefined);
  for (const config of [first, second]) assert.equal(Strategy.shouldRegenerate(config, hass, { ...hass, entities: { ...hass.entities } }), false);
});

test("PM2.5 has a tile if there is such an entity, always without the ventilation advice and else by a condition", () => {
  const tiles = (changes, config) => {
    const hass = house({ one: changes });
    return tilesOf({ cards: sectionsOf(hass, config).flatMap(({ cards }) => cards) })
      .filter(({ entity }) => roleOf(hass, entity) === "outdoor_pm25")
      .map(asksAdvice);
  };
  // Once below the weather and once in the column of the air.
  assert.deepEqual(tiles({ ...PM25, [RECOMMENDATION]: null }), [false, false]);
  assert.deepEqual(tiles(PM25, { ventilation: false }), [false, false]);
  assert.deepEqual(tiles(PM25), [true, true]);
  for (const config of [{}, { ventilation: false }]) {
    assert.deepEqual(tiles({}, config), []);
    assert.deepEqual(tiles(PM25, { ...config, pm25: false }), []);
  }
});

test("PM2.5 that comes and goes gets no column and no section for itself", () => {
  const others = { european_aqi: false, pm10: false, uv_index: false };
  const hass = house({ one: PM25 });
  const [, , weather, ...more] = sectionsOf(hass, others);
  assert.equal(more.length, 0);
  assert.deepEqual(cardsOf(weather), ["weather-forecast", "weather-forecast", "tile", "markdown"]);
  assert.equal(asksAdvice(weather), false);
  // Without the advice it always stays, in the column of the air.
  assert.equal(sectionsOf(hass, { ...others, ventilation: false }).length, 4);
  const [, , air] = sectionsOf(house({ one: { ...PM25, weather: false } }), others);
  assert.deepEqual([cardsOf(air), asksAdvice(air)], [["tile", "markdown"], true]);
});

test("an advice that is hidden here and one that is disabled leave no card together", () => {
  const sections = sectionsOf(house({ one: { [LAUNDRY]: null, [RIDING]: null } }), { ventilation: false });
  assert.ok(!sections.flatMap(cardsOf).includes("custom:skyluma-card"));
});

const creditCards = (sections) => sections.flatMap((section) => section.cards).filter((card) => card.type === "markdown");

// What the texts become is tested by tests/test_credits.py, with Home Assistant's own templates.
test("native cards are credited where the card does not do it", () => {
  const credit = (config, changes = {}) => creditOf(sectionsOf(house({ one: changes }), config));
  const riding = /'sensor\.renamed_one_17_mg', 'attribution'\) is none/;
  // Riding names the source of the air, but only while there is weather. Laundry never does.
  assert.match(credit({ ventilation: false }), riding);
  assert.match(credit({ ventilation: false, laundry: false }), riding);
  const laundry = credit({ ventilation: false, riding: false });
  assert.doesNotMatch(laundry, /weather\.\w+'|is none/);
  assert.match(laundry, /sensor\./);
  assert.match(credit({ ventilation: false, laundry: false, riding: false }), /weather\.called_one.*sensor\./);
  assert.match(credit({ laundry: false, riding: false }), /'outdoor_temperature'\) is none.*'outdoor_pm25'\) is none/);
  assert.match(credit({ riding: false }), /'outdoor_pm25_status'\) != 'stale'/);
  // With both, neither may name it.
  assert.match(credit({}), /'outdoor_pm25'\) is none.*'attribution'\) is none/);
  // Laundry and riding are without a source just when there is no weather to credit.
  for (const config of [{}, { ventilation: false }, { riding: false }, { laundry: false }]) assert.match(credit(config), /set weather = none or/);
  // A disabled entity counts like a hidden one.
  assert.equal(credit({}, { [RIDING]: null }), credit({ riding: false }));
  // What has no value is not shown, and so not credited.
  assert.match(credit({ riding: false }), /select\('has_value'\)/);
});

test("the credit beside native cards has the logo of the theme, once", () => {
  for (const [darkMode, name] of [[false, "openweather-logo.png"], [true, "openweather-logo-negative.png"]]) {
    for (const config of COMBINATIONS) {
      for (const { content } of creditCards(sectionsOf({ ...house(), themes: { darkMode } }, config))) {
        const logos = (content.match(LOGO) ?? []).map((logo) => /openweather-logo[^"]*/.exec(logo)[0]);
        // The air alone has none.
        assert.deepEqual(logos, content.includes("set weather = none") ? [] : [name]);
        // Only while OpenWeather is named.
        if (logos.length) assert.ok(content.indexOf("{% if provider == 'openweather' %}") < content.search(LOGO));
      }
    }
  }
});

/** The page as Home Assistant keeps it: told of every change, and generated anew when that is asked for. */
async function openDashboard(config, first) {
  let hass = first;
  let text = JSON.stringify(await Strategy.generate(config, hass));
  let times = 0;
  return {
    async becomes(changes) {
      const before = hass;
      hass = { ...hass, ...changes };
      if (!Strategy.shouldRegenerate(config, before, hass)) return false;
      times += 1;
      text = JSON.stringify(await Strategy.generate(config, hass));
      return true;
    },
    // Asked again before it was generated, as when changes follow each other closely.
    asks: (changes) => {
      const before = hass;
      hass = { ...hass, ...changes };
      return Strategy.shouldRegenerate(config, before, hass);
    },
    logos: () => new Set([...text.matchAll(/openweather-logo[^"\\]*/g)].map(([name]) => name)),
    times: () => times,
    states: () => hass.states,
  };
}
const DARK = { themes: { darkMode: true } };
const LIGHT = { themes: { darkMode: false } };
const DARK_LOGO = new Set(["openweather-logo-negative.png"]);
const LIGHT_LOGO = new Set(["openweather-logo.png"]);
const OPEN_METEO_SAID = "Weather data by Open-Meteo.com (CC BY 4.0). UV index from CAMS by Open-Meteo.com (CC BY 4.0).";
const OPEN_WEATHER_SAID = "Weather data by OpenWeather, provided through SkyLuma. UV index from CAMS by Open-Meteo.com (CC BY 4.0).";
const weatherOf = (attribution, state = "sunny", place = "one") => ({ [`weather.called_${place}`]: { state, attributes: { attribution } } });
const withWeather = (hass, ...weather) => ({ ...hass, ...LIGHT, states: Object.assign({}, hass.states, ...weather) });
const NOTHING_SHOWN = { ventilation: false, laundry: false, riding: false };
const ONLY_VENTILATION = { laundry: false, riding: false };

test("another theme leaves the dashboard alone while no logo is shown", async () => {
  // Whatever is opened on the page stays open.
  const some = COMBINATIONS.filter((hidden) => !(hidden.laundry === false && hidden.riding === false));
  const cases = [
    ...COMBINATIONS.map((config) => [config, weatherOf(OPEN_METEO_SAID)]),
    // The SkyLuma card names the weather and changes its own logo.
    ...some.map((config) => [config, weatherOf(OPEN_WEATHER_SAID)]),
    [NOTHING_SHOWN, weatherOf(OPEN_WEATHER_SAID, "unavailable")],
    [NOTHING_SHOWN, weatherOf(undefined)],
    [NOTHING_SHOWN, {}],
  ];
  for (const [config, weather] of cases) {
    const page = await openDashboard({ type: "custom:skyluma", ...config }, withWeather(house(), weather));
    for (const theme of [DARK, LIGHT, DARK]) assert.equal(await page.becomes(theme), false, JSON.stringify([config, weather]));
  }
});

test("the ventilation advice that names OpenWeather needs no other dashboard either", async () => {
  const temperature = (attributes) => ({ [RECOMMENDATION]: { state: "ventilate", attributes } });
  for (const [attributes, anew] of [
    [{ outdoor_temperature: 18 }, false],
    [{ outdoor_temperature: 0 }, false],
    [{ outdoor_temperature: null, outdoor_temperature_status: "stale" }, false],
    // It holds nothing from the weather, so the credit beside the native cards shows the logo.
    [{ outdoor_temperature: null, outdoor_temperature_status: "missing" }, true],
  ]) {
    const first = withWeather(house({ one: temperature(attributes) }), weatherOf(OPEN_WEATHER_SAID));
    const page = await openDashboard({ type: "custom:skyluma", ...ONLY_VENTILATION }, first);
    assert.equal(await page.becomes(DARK), anew, JSON.stringify(attributes));
  }
});

test("the logo that is shown follows the theme, in both directions", async () => {
  // Also with an unknown condition, while the weather card has values.
  for (const state of ["sunny", "unknown"]) {
    const page = await openDashboard({ ...NOTHING_SHOWN }, withWeather(house(), weatherOf(OPEN_WEATHER_SAID, state)));
    assert.deepEqual(page.logos(), LIGHT_LOGO);
    assert.equal(await page.becomes(DARK), true);
    assert.deepEqual(page.logos(), DARK_LOGO);
    assert.equal(await page.becomes(LIGHT), true);
    assert.deepEqual(page.logos(), LIGHT_LOGO);
  }
});

test("one location with a logo is enough among several", async () => {
  const places = house({ one: {}, two: {} });
  for (const [one, two] of [[OPEN_METEO_SAID, OPEN_WEATHER_SAID], [OPEN_WEATHER_SAID, OPEN_METEO_SAID]]) {
    const mixed = withWeather(places, weatherOf(one), weatherOf(two, "sunny", "two"));
    const page = await openDashboard({ ...NOTHING_SHOWN }, mixed);
    assert.equal(await page.becomes(DARK), true);
    assert.deepEqual(page.logos(), DARK_LOGO);
  }
});

test("a logo that comes after the theme has changed is that of the theme", async () => {
  const later = [
    ["another provider", weatherOf(OPEN_METEO_SAID)],
    ["weather that was unavailable", weatherOf(OPEN_WEATHER_SAID, "unavailable")],
    ["a late start without any weather", {}],
  ];
  for (const [what, weather] of later) {
    const page = await openDashboard({ ...NOTHING_SHOWN }, withWeather(house(), weather));
    assert.equal(await page.becomes(DARK), false, what);
    const states = { ...page.states(), ...weatherOf(OPEN_WEATHER_SAID) };
    assert.equal(await page.becomes({ states }), true, what);
    assert.deepEqual(page.logos(), DARK_LOGO, what);
    assert.equal(await page.becomes({ states: { ...states, ...weatherOf(OPEN_WEATHER_SAID, "rainy") } }), false, what);
  }
});

test("without a change of the theme the weather never asks for another dashboard", async () => {
  for (const theme of [LIGHT, DARK]) {
    const page = await openDashboard({ ...NOTHING_SHOWN }, { ...withWeather(house(), weatherOf(OPEN_METEO_SAID)), ...theme });
    for (const [said, state] of [[OPEN_WEATHER_SAID, "sunny"], [OPEN_WEATHER_SAID, "unavailable"], [OPEN_WEATHER_SAID, "rainy"], [OPEN_METEO_SAID, "sunny"]]) {
      assert.equal(await page.becomes({ states: { ...page.states(), ...weatherOf(said, state) } }), false);
    }
    assert.equal(page.times(), 0);
  }
});

test("a wrong logo is said once, so that frequent values do not put the new dashboard off", async () => {
  const page = await openDashboard({ ...NOTHING_SHOWN }, withWeather(house(), weatherOf(OPEN_WEATHER_SAID)));
  assert.equal(page.asks(DARK), true);
  for (const state of ["cloudy", "rainy"]) {
    assert.equal(page.asks({ states: { ...page.states(), ...weatherOf(OPEN_WEATHER_SAID, state) } }), false);
  }
});

test("a theme that changed while the page was loading gets its logo at the first change", async () => {
  // The dashboard was generated for one theme, and every change told since has the other on both sides.
  for (const [first, then, logo] of [[LIGHT, DARK, DARK_LOGO], [DARK, LIGHT, LIGHT_LOGO]]) {
    const loading = (weather) => {
      const hass = { ...withWeather(house(), weather), ...first };
      return [hass, { ...hass, ...then }];
    };
    const config = { ...NOTHING_SHOWN };
    const [hass, loaded] = loading(weatherOf(OPEN_WEATHER_SAID));
    await Strategy.generate(config, hass);
    const later = (state) => ({ ...loaded, states: { ...loaded.states, ...weatherOf(OPEN_WEATHER_SAID, state) } });
    assert.equal(Strategy.shouldRegenerate(config, loaded, later("cloudy")), true);
    // Not again before it is generated, and not after that either.
    assert.equal(Strategy.shouldRegenerate(config, later("cloudy"), later("rainy")), false);
    const anew = JSON.stringify(await Strategy.generate(config, later("rainy")));
    assert.deepEqual(new Set(anew.match(/openweather-logo[^"\\]*/g)), logo);
    assert.equal(Strategy.shouldRegenerate(config, later("rainy"), later("sunny")), false);

    // Without a logo the page stays as it is.
    const other = { ...NOTHING_SHOWN };
    const [quiet, shown] = loading(weatherOf(OPEN_METEO_SAID));
    await Strategy.generate(other, quiet);
    assert.equal(Strategy.shouldRegenerate(other, shown, { ...shown, states: { ...shown.states } }), false);
  }
});

test("each dashboard that is generated can ask for the logo again", async () => {
  const page = await openDashboard({ ...NOTHING_SHOWN }, withWeather(house(), weatherOf(OPEN_WEATHER_SAID)));
  for (const [theme, logo] of [[DARK, DARK_LOGO], [LIGHT, LIGHT_LOGO], [DARK, DARK_LOGO]]) {
    assert.equal(await page.becomes(theme), true);
    assert.deepEqual(page.logos(), logo);
    assert.equal(await page.becomes({ states: { ...page.states() } }), false);
  }
  assert.equal(page.times(), 3);
});

test("what else changes is still noticed after another theme", async () => {
  const hass = withWeather(house({ one: {}, two: {} }), weatherOf(OPEN_METEO_SAID));
  const page = await openDashboard({ ...NOTHING_SHOWN }, hass);
  assert.equal(await page.becomes(DARK), false);
  assert.equal(await page.becomes({ entities: { ...hass.entities } }), false);
  assert.equal(await page.becomes({ devices: { ...hass.devices, one: { ...hass.devices.one, name_by_user: "Cabin" } } }), true);
  assert.deepEqual(page.logos(), DARK_LOGO);
});

test("a credit that becomes empty stays on the page, to return with the data", () => {
  for (const riding of [true, false]) {
    for (const laundry of [true, false]) {
      for (const ventilation of [true, false]) {
        const cards = creditCards(sectionsOf(house(), { ventilation, laundry, riding }));
        assert.equal(cards.length, 2);
        for (const card of cards) {
          assert.equal(card.text_only, true);
          // Home Assistant would take the empty card off the page and end its template.
          assert.equal("show_empty" in card, false);
        }
      }
    }
  }
});

test("while riding has a result no credit is asked for beside it", () => {
  const [, , weather, air] = sectionsOf(house());
  const silent = { condition: "state", entity: "sensor.renamed_one_17_mg", state: ["unknown", "unavailable"] };
  assert.deepEqual(creditCards([air])[0].visibility, [silent]);
  assert.deepEqual(creditCards([weather])[0].visibility, [silent, { condition: "view_columns", max: 2 }]);
  assert.deepEqual(creditCards([sectionsOf(house(), { riding: false })[3]])[0].visibility, undefined);
});

// Every choice of what the weather shows: the current weather, the days and the hours.
const WEATHER_CHOICES = [0, 1, 2, 3, 4, 5, 6, 7].map((bits) =>
  Object.fromEntries(GROUPS.weather.map((option, at) => [option, Boolean(bits & (1 << at))])),
);

test("a forecast is there only while the weather is available, and one tile says when it is not", async () => {
  const hass = house({ one: {}, two: {} });
  for (const config of WEATHER_CHOICES) {
    const expected = [...(config.current || config.daily ? ["daily"] : []), ...(config.hourly ? ["hourly"] : [])];
    for (const sections of [sectionsOf(hass, config), buildView(hass, config).sections]) {
      for (const place of ["one", "two"]) {
        const entity = `weather.called_${place}`;
        const cards = sections.flatMap((section) => section.cards).filter((card) => card.entity === entity);
        const forecasts = cards.filter((card) => card.type === "weather-forecast");
        assert.deepEqual(forecasts.map((card) => card.forecast_type), expected);
        for (const card of forecasts) {
          assert.deepEqual(card.visibility, [{ condition: "state", entity, state_not: "unavailable" }]);
        }
        const tiles = cards.filter((card) => card.type === "tile");
        assert.equal(tiles.length, expected.length ? 1 : 0);
        for (const tile of tiles) {
          assert.deepEqual([tile.name, tile.visibility], [place, [{ condition: "state", entity, state: "unavailable" }]]);
        }
      }
    }
  }
  const disabled = sectionsOf(house({ one: { weather: false } }));
  assert.ok(!nativeEntities(disabled).some((id) => id?.startsWith("weather.")));
});

test("the UV index begins with its category", () => {
  const hass = house();
  const content = Object.fromEntries(tilesOf(sectionsOf(hass)[3]).map((card) => [roleOf(hass, card.entity), card.state_content]));
  assert.deepEqual(content.uv_index, ["category", "state"]);
  assert.deepEqual(content.european_aqi, ["state", "category"]);
});

test("the headings stand out only where there are several locations", () => {
  const marked = (hass) => sectionsOf(hass).filter((section) => section.background).map((section) => section.cards[0].type);
  assert.deepEqual(marked(house()), []);
  assert.deepEqual(marked(house({ one: {}, two: {} })), ["heading", "heading"]);
});

/* ---------- Registries that are late or incomplete ---------- */

test("without the registries the dashboard waits, and is written once they are there", async () => {
  const hass = house({ one: {}, two: {} });
  for (const missing of [null, undefined]) {
    for (const early of [{ devices: missing }, { entities: missing }, { entities: missing, devices: missing }]) {
      const config = { type: "custom:skyluma" };
      const before = { ...hass, ...early };
      const { views } = await Strategy.generate(config, before);
      assert.deepEqual(views[0].sections.map(cardsOf), [["custom:skyluma-card"]]);
      assert.match(describe(before, {}).problem, /appears by itself/);
      assert.equal(Strategy.shouldRegenerate(config, before, before), false);
      assert.equal(Strategy.shouldRegenerate(config, before, hass), true);
      assert.deepEqual(await Strategy.generate(config, hass), buildDashboard(hass, {}));
      assert.equal(Strategy.shouldRegenerate(config, before, hass), false);
    }
  }
});

test("a location whose device is not there yet has a neutral heading and comes last", async () => {
  const hass = house({ one: {}, two: {}, three: {} });
  const { three, ...devices } = hass.devices;
  const early = { ...hass, devices: { ...devices, two: { ...devices.two, name: null } } };
  const headings = (hass) => sectionsOf(hass).flatMap((section) => section.cards).filter((card) => card.type === "heading").map((card) => card.heading);
  assert.deepEqual(headings(early), ["SkyLuma location", "one", "SkyLuma location"]);
  const config = { type: "custom:skyluma" };
  await Strategy.generate(config, early);
  assert.equal(Strategy.shouldRegenerate(config, early, hass), true);
  assert.deepEqual(headings(hass), ["three", "two", "one"]);
  // Nothing in the registry breaks it.
  assert.equal(headings({ ...hass, entities: { ...hass.entities, gone: null } }).length, 3);
});

/* ---------- Users who may not see everything ---------- */

/** A page that was just opened: what one remembers of its locations must not reach another test. */
let pages = 0;
const openPage = () => import(`data:text/javascript;base64,${Buffer.from(`${SOURCE}
// page ${(pages += 1)}`).toString("base64")}`);

/** What such a user gets: the whole registry, and only some of the states. */
const limited = (hass, sees, changes = {}) => ({
  ...hass,
  user: { is_admin: false },
  config: { state: "RUNNING" },
  states: Object.fromEntries(Object.entries({ ...hass.states, ...weatherStates(hass) }).filter(([id]) => sees(hass.entities[id]))),
  ...changes,
});
const weatherStates = (hass) =>
  Object.fromEntries(Object.keys(hass.entities).filter((id) => id.startsWith("weather.")).map((id) => [id, { entity_id: id, state: "sunny", attributes: {} }]));

test("what a user may not see is left out, and a location only if that is all of it", () => {
  const hass = house({ one: PM25, two: {} });
  const seen = sectionsOf(limited(hass, (entry) => entry.device_id === "one" && entry.translation_key !== RECOMMENDATION));
  assert.deepEqual(seen[0].cards.map((card) => card.heading), ["one"]);
  assert.equal(seen.filter((section) => section.cards[0].type === "heading").length, 1);
  // PM2.5 has its tile, because this user has no ventilation advice that shows it.
  assert.ok(nativeEntities(seen).map((id) => roleOf(hass, id)).includes("outdoor_pm25"));
  assert.deepEqual(sectionsOf(limited(hass, () => true)), sectionsOf(hass));
  const [only, ...more] = sectionsOf(limited(hass, () => false));
  assert.equal(more.length, 0);
  assert.match(only.cards[0].content, /no access to any/);
});

test("late or unavailable is not the same as out of reach", () => {
  const hass = house({ one: {}, two: {} });
  const all = sectionsOf(hass);
  // An administrator sees everything, so a missing state is a late one.
  for (const state of ["STARTING", "RUNNING"]) {
    assert.deepEqual(sectionsOf(limited(hass, () => false, { user: { is_admin: true }, config: { state } })), all);
  }
  const down = limited(hass, () => true);
  down.states = Object.fromEntries(Object.entries(down.states).map(([id, state]) => [id, { ...state, state: "unavailable" }]));
  assert.deepEqual(sectionsOf(down), all);
});

test("until Home Assistant runs, a location without any state is not named", async () => {
  const hass = house({ one: {}, two: {} });
  const nobody = () => false;
  const early = [{ config: { state: "NOT_RUNNING" } }, { config: { state: "STARTING" } }, { config: undefined }, { states: null }];
  for (const changes of early) {
    const page = await openPage();
    const { views } = page.buildDashboard(limited(hass, nobody, changes), {});
    // Only the card, which says that it waits and has the name once a state comes.
    assert.deepEqual(views[0].sections.map((section) => section.cards), [
      [{ type: "custom:skyluma-card", device_id: "two", card_style: "compact" }],
      [{ type: "custom:skyluma-card", device_id: "one", card_style: "compact" }],
    ]);
    assert.doesNotMatch(JSON.stringify(views), /SkyLuma (one|two)|called_/);
  }
  const page = await openPage();
  const starting = { config: { state: "STARTING" } };
  const card = { device_id: "one" };
  assert.match(page.describe(limited(hass, nobody, starting), card).problem, /appears by itself/);
  assert.equal(page.describe(limited(hass, () => true, starting), card).place, "one");
  // One state is enough to know that the location is theirs.
  const [first, second] = page.buildDashboard(limited(hass, (entry) => entry.device_id === "two", starting), {}).views[0].sections;
  assert.equal(first.cards[0].heading, "two");
  assert.equal(second.cards[0].type, "custom:skyluma-card");
  // Everything hidden: no card that would say something else.
  const hidden = page.buildDashboard(limited(hass, nobody, starting), { ventilation: false, laundry: false, riding: false });
  for (const section of hidden.views[0].sections) assert.match(section.cards[0].content, /Home Assistant is starting/);
});

test("an open page keeps the locations it showed while Home Assistant restarts", async () => {
  const hass = house({ one: {}, two: {} });
  const page = await openPage();
  const names = (hass) => page.buildDashboard(hass, {}).views[0].sections.map((section) => section.cards[0].heading).filter(Boolean);
  const restarting = limited(hass, () => false, { config: { state: "NOT_RUNNING" } });
  assert.deepEqual(names(restarting), []);
  assert.deepEqual(names(limited(hass, (entry) => entry.device_id === "one")), ["one"]);
  assert.deepEqual(names(restarting), ["one"]);
  // What was taken away meanwhile is not remembered.
  assert.deepEqual(names(limited(hass, (entry) => entry.device_id === "two")), ["two"]);
  assert.deepEqual(names(restarting), ["two"]);
});

test("the card tells a user without access so, and does not ask them to wait", () => {
  const hass = house();
  assert.match(describe(limited(hass, () => false), { device_id: "one" }).problem, /no access/);
  assert.match(describe(limited(hass, () => false, { config: { state: "STARTING" } }), { device_id: "one" }).problem, /appears by itself/);
});

test("what is only hidden is not called out of reach", () => {
  const NOTHING_NOW = "Nothing is currently shown for this location.";
  const roles = (...roles) => (entry) => roles.includes(entry.translation_key);
  const notes = (sections) => sections.flatMap((section) => section.cards).filter((card) => card.type === "markdown").map((card) => card.content);
  const headings = (sections) => sections.map((section) => section.cards[0].heading).filter(Boolean);
  const laundry = { laundry: false };

  // One location, of which the user may see the laundry alone.
  const hass = house();
  let seen = sectionsOf(limited(hass, roles(LAUNDRY)), laundry);
  assert.deepEqual([headings(seen), notes(seen)], [["one"], [NOTHING_NOW]]);
  // Shown, unavailable or not, it has its card.
  assert.equal(sectionsOf(limited(hass, roles(LAUNDRY)))[1].cards[0].type, "custom:skyluma-card");
  const down = limited(house({ one: { [LAUNDRY]: { state: "unavailable" } } }), roles(LAUNDRY));
  assert.equal(sectionsOf(down)[1].cards[0].type, "custom:skyluma-card");
  assert.deepEqual(notes(sectionsOf(down, laundry)), [NOTHING_NOW]);

  // Several: the one that is out of reach is left out, the other is not.
  const two = house({ one: {}, two: {} });
  seen = sectionsOf(limited(two, (entry) => entry.device_id === "one" && entry.translation_key === LAUNDRY), laundry);
  assert.deepEqual([headings(seen), notes(seen)], [["one"], [NOTHING_NOW]]);
  seen = sectionsOf(limited(two, roles(LAUNDRY)), laundry);
  assert.deepEqual([headings(seen), notes(seen)], [["two", "one"], [NOTHING_NOW, NOTHING_NOW]]);

  // What no dashboard shows is no access to the location.
  assert.match(notes(sectionsOf(limited(hass, roles("feedback_status")), laundry))[0], /no access to any/);
  assert.match(notes(sectionsOf(limited(hass, () => false), laundry))[0], /no access to any/);

  // Everything that could be shown is disabled: who can change it is told how.
  const disabled = house({ one: { weather: false, european_aqi: null, outdoor_pm10: null, uv_index: null, ...NO_ADVICE } });
  assert.deepEqual(notes(sectionsOf(limited(disabled, () => true))), [NOTHING_NOW]);
  assert.match(notes(sectionsOf(disabled))[0], /in the settings of this dashboard/);

  // The card alone makes the same difference.
  const card = (hass, config) => describe(hass, { device_id: "one", ...config }).problem;
  assert.equal(card(limited(hass, roles(LAUNDRY)), laundry), NOTHING_NOW);
  assert.match(card(limited(hass, roles("feedback_status")), laundry), /no access/);
  assert.equal(card(limited(hass, () => true), { ventilation: false, laundry: false, riding: false }), NOTHING_NOW);
  assert.match(card(limited(hass, () => false), { ventilation: false, laundry: false, riding: false }), /no access/);
  assert.match(card(hass, { ventilation: false, laundry: false, riding: false }), /settings of this card/);
});

/* ---------- The page as a view and as cards ---------- */

const [offerAdvice, offerWeather, offerAir, offerFull] = window.customCards;
const Full = defined.get("skyluma-full-card");
const Weather = defined.get("skyluma-weather-card");
const Air = defined.get("skyluma-air-quality-card");
const View = defined.get("ll-strategy-view-skyluma");

/** The states of the native entities, which `house` leaves out. */
function awake(places) {
  const hass = house(places);
  for (const id of Object.keys(hass.entities).filter((id) => id.startsWith("weather."))) {
    hass.states[id] = { entity_id: id, state: "sunny", attributes: { attribution: `${WEATHER}.` } };
  }
  return { ...hass, config: { state: "RUNNING" } };
}

let observers = [];
globalThis.ResizeObserver = class {
  constructor(tell) {
    this.tell = tell;
    observers.push(this);
  }
  observe(element) {
    this.element = element;
  }
  disconnect() {
    this.element = undefined;
  }
};
let made = [];
/**
 * What is inside a conditional card stands for both, as one card that is on the
 * page while its conditions are met. It subscribes whenever it is put there.
 */
window.loadCardHelpers = async () => ({
  createCardElement({ conditions, card, ...config }) {
    assert.equal(config.type === "conditional", Boolean(conditions && card));
    const element = Object.assign(new FakeNode(config.type), { config: card ?? config, conditions, updates: 0, subscribed: 1 });
    Object.defineProperty(element, "hass", {
      get: () => element.last,
      set: (hass) => Object.assign(element, { last: hass, updates: element.updates + 1 }),
    });
    if (config.type === "custom:skyluma-card") element.setConfig = (next) => Object.assign(element, { config: next });
    made.push(element);
    return element;
  },
});

const isMet = ({ conditions, last }, hass = last) => !conditions || isVisible(hass, 1, { visibility: conditions });
/**
 * Several states of an entity that reach the page at once. Core tells a
 * conditional card of each, but the page has only the last.
 */
function arriveAtOnce(card, hass, entity, ...states) {
  const withState = (state) => ({ ...hass, states: { ...hass.states, [entity]: { ...hass.states[entity], ...state } } });
  for (const { element } of card._cards.values()) {
    let was = isMet(element);
    for (const is of states.map((state) => isMet(element, withState(state)))) {
      if (element.conditions && is && !was) element.subscribed += 1;
      was = is;
    }
  }
  card.hass = withState(states.at(-1));
}

/** Puts one of the cards on a page of this width, as Home Assistant does. */
async function put(Element, hass, config = {}, { width = 1200, around } = {}) {
  made = [];
  const card = new Element();
  const page = card.shadowRoot.getElementById("page");
  page.style = { setProperty: (name, value) => (page.style[name] = value) };
  card.shadowRoot.getElementById("example").hidden = true;
  card.around = around;
  card.setConfig(config);
  card.hass = hass;
  card.connectedCallback();
  const resize = (width) => card._observer.tell([{ contentRect: { width } }]);
  resize(width);
  await new Promise(setImmediate);
  const cards = () => page.childNodes.flatMap((section) => section.childNodes).filter((one) => isMet(one));
  return {
    card,
    page,
    resize,
    cards,
    example: card.shadowRoot.getElementById("example"),
    types: () => cards().map(({ config }) => config.type),
    find: (wanted) => cards().find(({ config }) => Object.entries(wanted).every(([key, value]) => config[key] === value)),
    headings: () => cards().filter(({ config }) => config.type === "heading").map(({ config }) => config.heading),
  };
}
const ADVICE_CARD = "custom:skyluma-card";

test("four cards are offered, each with a name, a description, a picture and its own page of help", () => {
  assert.deepEqual(window.customCards.map(({ type, name, preview }) => [type, name, preview]), [
    ["skyluma-card", "SkyLuma Recommendations", true],
    ["skyluma-weather-card", "SkyLuma Weather", true],
    ["skyluma-air-quality-card", "SkyLuma Air Quality", true],
    ["skyluma-full-card", "SkyLuma Full", true],
  ]);
  assert.equal(new Set(window.customCards.map(({ description }) => description)).size, 4);
  for (const { type, documentationURL } of window.customCards) {
    assert.ok(defined.has(type), type);
    // The page of help and the heading in it exist.
    const [, file, heading] = /blob\/main\/(docs\/[\w-]+\.md)(?:#([\w-]+))?$/.exec(documentationURL);
    const help = readFileSync(new URL(`../../${file}`, COMPONENT), "utf8");
    if (heading) assert.match(help.toLowerCase().replaceAll(" ", "-"), new RegExp(`^##-${heading}$`, "m"));
  }
});

test("every card has its own settings, and a label for each in every language", () => {
  const flat = (schema) => schema.flatMap((field) => (field.type === "expandable" ? flat(field.schema) : [field]));
  const names = (Element) => flat(Element.getConfigForm().schema).map(({ name }) => name);
  assert.deepEqual(names(Weather), ["device_id", "current", "daily", "hourly"]);
  assert.deepEqual(names(Air), ["device_id", "european_aqi", "us_aqi", "pm25", "pm10", "uv_index"]);
  assert.deepEqual(names(Full), ["device_id", "card_style", ...Object.values(GROUPS).flat()]);
  const groups = Full.getConfigForm().schema.filter(({ type }) => type === "expandable");
  assert.deepEqual(groups.map(({ title, flatten }) => [title, flatten]), [["Recommendations", true], ["Weather", true], ["Air Quality", true]]);
  try {
    for (const lang of LANGUAGES) {
      document.documentElement = { lang };
      for (const Element of [Card, Weather, Air, Full]) {
        const { schema, computeLabel, computeHelper } = Element.getConfigForm();
        assert.ok(flat(schema).every((field) => computeLabel(field)), lang);
        // Home Assistant shows "Select a device" there, so the helper says what is meant.
        assert.ok(computeHelper({ name: "device_id" }), lang);
        assert.equal(computeHelper({ name: "daily" }), undefined);
      }
    }
  } finally {
    delete document.documentElement;
  }
});

test("a location is stored only when it is the only one", () => {
  for (const [Element, alone, several] of [
    [Weather, { device_id: "one" }, {}],
    [Air, { device_id: "one" }, {}],
    // It shows every location, also one that is added later.
    [Full, { card_style: "compact" }, { card_style: "compact" }],
  ]) {
    assert.deepEqual(Element.getStubConfig(house()), alone);
    assert.deepEqual(Element.getStubConfig(house({ one: {}, two: {} })), several);
    assert.doesNotThrow(() => Element.getStubConfig({ entities: undefined }));
  }
});

test("an entity is answered with the cards that show it", () => {
  const hass = house({ two: {} });
  const id = (role) => Object.values(hass.entities).find((one) => one.translation_key === role && one.platform === "skyluma").entity_id;
  const suited = (entity) => window.customCards.filter((offer) => offer.getEntitySuggestion(hass, entity)).map(({ type }) => type);
  assert.deepEqual(suited(id(LAUNDRY)), ["skyluma-card", "skyluma-full-card"]);
  assert.deepEqual(suited("weather.called_two"), ["skyluma-weather-card", "skyluma-full-card"]);
  assert.deepEqual(suited(id("uv_index")), ["skyluma-air-quality-card"]);
  assert.deepEqual(suited(id("feedback_status")), []);
  assert.deepEqual(suited("sensor.other"), []);
  assert.deepEqual(suited("sensor.unknown"), []);
  assert.deepEqual(offerFull.getEntitySuggestion(hass, "weather.called_two").config, {
    type: "custom:skyluma-full-card", device_id: "two", card_style: "compact",
  });
  assert.deepEqual(offerAir.getEntitySuggestion(hass, id("uv_index")).config, { type: "custom:skyluma-air-quality-card", device_id: "two" });
  assert.equal(offerAdvice.getEntitySuggestion(hass, "weather.called_two"), null);
  assert.equal(offerWeather.getEntitySuggestion(hass, id(LAUNDRY)), null);
});

test("the example of several locations is named, cannot be used and is not stored", () => {
  const hass = home({ one: {}, two: {} });
  const card = new Card();
  card.setConfig({ card_style: "compact" });
  card.hass = hass;
  // On a dashboard in use the card asks for a location.
  assert.match(card._view.html, /There are several/);
  assert.equal(card._view.inert, false);

  card.around = {};
  card.connectedCallback();
  // In the list of cards there is nothing to choose yet, so only the place is told.
  assert.match(text(card._view.html), /Preview: one/);
  assert.doesNotMatch(card._view.html, /There are several/);
  assert.equal(card.marks.example, true);
  assert.match(card._view.html, /data-press=/);
  assert.equal(card._view.inert, true);
  assert.deepEqual(card._config, { card_style: "compact" });

  // Beside its settings it is the same, until a location is chosen.
  card.around = undefined;
  card.connectedCallback();
  assert.match(card._view.html, /There are several/);
  assert.equal(card.marks.example, false);
  card.preview = true;
  assert.match(text(card._view.html), /Preview: one\. There are several SkyLuma locations/);
  card.setConfig({ card_style: "compact", device_id: "two" });
  assert.doesNotMatch(card._view.html, /Preview/);
  assert.match(card._view.html, /class="place">two</);
  assert.equal(card._view.inert, false);
});

test("the example is a location that has what the card shows", () => {
  const card = new Card();
  card.setConfig({ ventilation: false, laundry: false });
  card.preview = true;
  card.hass = home({ one: { [RIDING]: null }, two: {} });
  assert.match(text(card._view.html), /Preview: two/);
});

test("the only location is no example of itself", () => {
  const card = new Card();
  card.setConfig({});
  card.preview = true;
  card.hass = home();
  assert.doesNotMatch(card._view.html, /Preview/);
  assert.equal(card._view.inert, false);
});

test("the number of columns is that of Home Assistant's sections", () => {
  assert.deepEqual([0, 300, 671, 672, 1023, 1024, 3000].map(columnsIn), [1, 1, 1, 2, 2, 3, 3]);
});

test("the conditions of a card are read as Home Assistant reads them", () => {
  const hass = { states: { a: { state: "on" } } };
  const seen = (columns, ...visibility) => isVisible(hass, columns, { visibility });
  assert.equal(isVisible(hass, 1, {}), true);
  assert.deepEqual([1, 2, 3].map((columns) => seen(columns, { condition: "view_columns", min: 3 })), [false, false, true]);
  assert.deepEqual([1, 2, 3].map((columns) => seen(columns, { condition: "view_columns", max: 2 })), [true, true, false]);
  assert.equal(seen(1, { condition: "state", entity: "a", state: ["x", "on"] }), true);
  assert.equal(seen(1, { condition: "state", entity: "a", state: ["x"] }), false);
  assert.equal(seen(1, { condition: "state", entity: "a", state_not: "on" }), false);
  // One that is gone is unavailable.
  assert.equal(seen(1, { condition: "state", entity: "b", state_not: "unavailable" }), false);
  assert.equal(seen(3, { condition: "view_columns", min: 3 }, { condition: "state", entity: "a", state: "x" }), false);
});

test("the full card shows what the dashboard shows, at every width", async () => {
  const hass = awake({ one: {}, two: {} });
  const sections = sectionsOf(hass);
  const { page, resize, cards } = await put(Full, hass);
  for (const [width, columns] of [[1200, 3], [800, 2], [360, 1]]) {
    resize(width);
    const wanted = sections.filter((one) => isVisible(hass, columns, one)).map((one) => one.cards.filter((card) => isVisible(hass, columns, card)));
    assert.deepEqual(
      page.childNodes.map((section) => section.childNodes.map(({ config }) => config)),
      wanted.map((own) => own.map(({ visibility: _when, grid_options: _size, ...config }) => config)),
    );
    assert.equal(page.style["--columns"], columns);
  }
  assert.ok(cards().every((card) => card.last === hass));
});

test("no column stays empty where a location has little to show", async () => {
  const { page } = await put(Full, awake(), { ventilation: false, laundry: false, riding: false, european_aqi: false, us_aqi: false, pm25: false, pm10: false, uv_index: false });
  assert.equal(page.style["--columns"], 1);
});

test("one location, all of them, and one that is gone", async () => {
  const hass = awake({ one: {}, two: {} });
  assert.deepEqual((await put(Full, hass)).headings(), ["two", "one"]);
  assert.deepEqual((await put(Full, hass, { device_id: "one" })).headings(), ["one"]);
  assert.deepEqual((await put(Full, hass, { show_name: false })).headings(), []);
  const gone = await put(Full, hass, { device_id: "gone" });
  assert.deepEqual(gone.cards().map(({ config }) => config), [{ type: ADVICE_CARD, device_id: "gone" }]);
  assert.deepEqual((await put(Full, home({}))).types(), [ADVICE_CARD]);
});

test("the weather and the air have a card each, with no other group in it", async () => {
  const hass = awake({ one: { outdoor_pm25: { state: "8", attributes: {} } } });
  const weather = await put(Weather, hass, { device_id: "one" });
  assert.deepEqual(weather.types(), ["weather-forecast", "weather-forecast", "markdown"]);
  const air = await put(Air, hass, { device_id: "one" });
  assert.deepEqual(air.types(), ["heading", "tile", "tile", "tile", "tile", "markdown"]);
  // PM2.5 as well, which the recommendations show in the full card.
  assert.ok(air.cards().some(({ config }) => config.entity === Object.values(hass.entities).find((one) => one.translation_key === "outdoor_pm25").entity_id));
  // What another group is called is no setting of this card, and brings nothing back.
  assert.deepEqual((await put(Weather, hass, { laundry: true, uv_index: true })).types(), weather.types());
});

// What the Ventilation recommendation sensor can have, and whether the advice then shows PM2.5.
const NO_INDOOR = { indoor_pm25: null, indoor_pm25_status: "missing" };
const NO_OUTDOOR = { outdoor_pm25: null, outdoor_pm25_status: "stale" };
const AIR_CASES = {
  "no indoor sensor": [{ state: "insufficient_data", attributes: { ...NO_INDOOR, indoor_sensor_problem: "not_configured" } }, false],
  "only temperature and humidity": [{ state: "no_action_needed", attributes: NO_INDOOR }, false],
  "ventilate because of humidity": [{ state: "ventilate", attributes: NO_INDOOR }, false],
  "both values": [{}, true],
  "indoor stale": [{ state: "insufficient_data", attributes: { indoor_pm25: null, indoor_pm25_status: "stale", indoor_sensor_problem: "too_old" } }, true],
  "outdoor stale": [{ state: "insufficient_data", attributes: NO_OUTDOOR }, true],
  "neither": [{ state: "insufficient_data", attributes: { ...NO_INDOOR, ...NO_OUTDOOR } }, false],
  "advice unavailable": [{ state: "unavailable", attributes: { ...NO_INDOOR, ...NO_OUTDOOR } }, false],
};
const CONDITIONS_NOW = { ventilation_conditions: { state: "favourable", attributes: { summary: "Dry", attribution: "x" } } };

test("the full card has PM2.5 once in every situation, style and setting", async () => {
  for (const [name, [advice, inAdvice]] of Object.entries(AIR_CASES)) {
    for (const card_style of styles) {
      for (const pm25 of [undefined, true, false]) {
        for (const ventilation of [true, false]) {
          const hass = awake({ one: { ...PM25, ...CONDITIONS_NOW, [RECOMMENDATION]: advice } });
          const page = await put(Full, hass, { card_style, ventilation, ...(pm25 === undefined ? {} : { pm25 }) });
          const tiles = page.cards().filter(({ config }) => config.type === "tile" && roleOf(hass, config.entity) === "outdoor_pm25");
          const own = page.find({ type: ADVICE_CARD });
          const compared = Boolean(describe(hass, own.config).advice.find(({ role }) => role === RECOMMENDATION)?.air);
          const where = [name, card_style, pm25, ventilation].join(", ");
          assert.equal(compared, ventilation && inAdvice, where);
          assert.equal(tiles.length, pm25 !== false && !compared ? 1 : 0, where);
        }
      }
    }
  }
});

test("PM2.5 changes its place while the page is open, and nothing else is made anew", async () => {
  const at = (advice) => awake({ one: { ...PM25, ...CONDITIONS_NOW, [RECOMMENDATION]: advice } });
  const { card, cards, find } = await put(Full, at({}));
  const stays = cards().filter(({ config }) => config.type !== "markdown");
  const tile = () => cards().filter(({ config }) => config.entity?.startsWith("sensor.") && roleOf(card._hass, config.entity) === "outdoor_pm25").length;
  for (const name of ["both values", "no indoor sensor", "indoor stale", "only temperature and humidity", "both values"]) {
    const [advice, inAdvice] = AIR_CASES[name];
    card.hass = at(advice);
    assert.equal(tile(), inAdvice ? 0 : 1, name);
    for (const element of stays) assert.ok(cards().includes(element), name);
  }
  assert.ok(find({ type: ADVICE_CARD }));
});

test("who may not see the advice has PM2.5 as a tile", async () => {
  const hass = awake({ one: PM25 });
  const sees = (...roles) => limited(hass, ({ translation_key: role }) => roles.includes(role));
  const pm25 = async (hass) => (await put(Full, hass)).cards().filter(({ config }) => config.type === "tile").length;
  assert.equal(await pm25(sees("outdoor_pm25", LAUNDRY)), 1);
  assert.equal(await pm25(sees("outdoor_pm25", RECOMMENDATION)), 0);
  assert.equal(await pm25(sees(RECOMMENDATION)), 0);
  // The dashboard does not ask about an entity out of reach.
  const [tile] = tilesOf({ cards: sectionsOf(sees("outdoor_pm25", LAUNDRY)).flatMap(({ cards }) => cards) });
  assert.equal(asksAdvice(tile), false);
});

test("only where the advice is beside it the switch of PM2.5 is explained", () => {
  const helper = (Element) => Element.getConfigForm().computeHelper({ name: "pm25" });
  assert.match(helper(Full), /while the ventilation recommendation does not show it/);
  assert.equal(helper(Air), undefined);
});

test("every detail can be hidden, in the card, the view and the dashboard", async () => {
  const hass = awake();
  const entity = (role) => Object.values(hass.entities).find((one) => one.translation_key === role).entity_id;
  for (const [option, role] of [["european_aqi", "european_aqi"], ["pm10", "outdoor_pm10"], ["uv_index", "uv_index"]]) {
    const { find } = await put(Air, hass, { [option]: false });
    assert.equal(find({ entity: entity(role) }), undefined, option);
    for (const build of [(config) => sectionsOf(hass, config), (config) => buildView(hass, config).sections]) {
      assert.ok(nativeEntities(build({})).includes(entity(role)));
      assert.ok(!nativeEntities(build({ [option]: false })).includes(entity(role)), option);
    }
  }
  const forecasts = async (config) => {
    const { cards } = await put(Weather, hass, config);
    return cards().filter(({ config }) => config.type === "weather-forecast").map(({ config: { show_current, show_forecast, forecast_type } }) => [show_current, show_forecast, forecast_type]);
  };
  assert.deepEqual(await forecasts({}), [[true, true, "daily"], [false, true, "hourly"]]);
  assert.deepEqual(await forecasts({ current: false }), [[false, true, "daily"], [false, true, "hourly"]]);
  assert.deepEqual(await forecasts({ daily: false }), [[true, false, "daily"], [false, true, "hourly"]]);
  assert.deepEqual(await forecasts({ hourly: false }), [[true, true, "daily"]]);
  assert.deepEqual(await forecasts({ current: false, daily: false }), [[false, true, "hourly"]]);
  for (const Element of [Weather, Air, Full]) {
    assert.throws(() => new Element().setConfig({ hourly: "no" }), /hourly/);
    assert.throws(() => Element.getConfigForm().assertConfig({ uv_index: 1 }), /uv_index/);
  }
});

test("the place is named once in the card of the weather", async () => {
  const hass = awake();
  const { headings, find } = await put(Weather, hass);
  assert.deepEqual([headings(), find({ show_current: true }).config.name], [[], "one"]);
  // Without the current weather nothing else names it.
  assert.deepEqual((await put(Weather, hass, { current: false })).headings(), ["one"]);
});

test("a card that is set to show nothing says so", async () => {
  const all = Object.fromEntries(GROUPS.weather.map((option) => [option, false]));
  const { cards } = await put(Weather, awake(), { ...all, show_name: false });
  assert.deepEqual(cards().map(({ config }) => config.content), [TEXTS.en.nothingShown]);
});

test("a new value reaches every card and makes none anew", async () => {
  const hass = awake({ one: {}, two: {} });
  const { card, cards } = await put(Full, hass);
  const before = cards();
  const count = made.length;
  assert.equal(count, before.length);
  const next = { ...hass, states: { ...hass.states, "weather.called_one": { ...hass.states["weather.called_one"], state: "rainy" } } };
  card.hass = next;
  assert.deepEqual(cards(), before);
  assert.equal(made.length, count);
  assert.ok(before.every((one) => one.last === next));
});

test("what is nobody's business here is not even looked at", async () => {
  const hass = awake();
  const { card } = await put(Full, hass);
  let drawn = 0;
  card._draw = () => (drawn += 1);
  card.hass = { ...hass, states: { ...hass.states, "light.kitchen": { state: "on" } } };
  assert.equal(drawn, 0);
  card.hass = { ...hass, states: { ...hass.states, "weather.called_one": { state: "unavailable", attributes: {} } } };
  assert.equal(drawn, 1);
});

test("the registry is searched once, and again only when Home Assistant gives another one", async () => {
  const hass = awake({ one: {}, two: {} });
  const own = hass.entities;
  let searched = 0;
  const watched = (entities) => new Proxy(entities, { ownKeys: (all) => ((searched += 1), Reflect.ownKeys(all)) });
  hass.entities = watched(own);
  const { card, headings } = await put(Full, hass);
  const advice = place(hass, { device_id: "one" });
  const states = { ...hass.states, "weather.called_one": { ...hass.states["weather.called_one"], state: "rainy" } };
  const show = (changes) => [card, advice].forEach((one) => (one.hass = { ...hass, states, ...changes }));
  show({});
  assert.equal(searched, 1);
  // One entity fewer, a location fewer, and all of them back.
  const keep = (wanted) => watched(Object.fromEntries(Object.entries(own).filter(([, entry]) => wanted(entry))));
  const has = (role) => advice._view.html.includes(`data-toggle="${role}"`);
  show({ entities: keep((entry) => entry.translation_key !== LAUNDRY) });
  assert.deepEqual([searched, has(LAUNDRY), has(RIDING)], [2, false, true]);
  show({ entities: keep((entry) => entry.device_id !== "one") });
  assert.deepEqual([searched, headings()], [3, ["two"]]);
  assert.match(advice._view.html, /was not found/);
  show({});
  assert.deepEqual([searched, headings(), has(LAUNDRY)], [3, ["two", "one"], true]);
});

test("the recommendations stay, with what is opened in them, through every change of the settings and the width", async () => {
  const hass = awake();
  const { card, find, resize } = await put(Full, hass);
  const advice = find({ type: ADVICE_CARD });
  card.setConfig({ card_style: "tiles", riding: false });
  assert.equal(find({ type: ADVICE_CARD }), advice);
  assert.deepEqual([advice.config.card_style, advice.config.riding], ["tiles", false]);
  for (const width of [360, 800, 1200]) resize(width);
  assert.equal(find({ type: ADVICE_CARD }), advice);
  // The forecasts as well: a new one would subscribe again.
  assert.equal(made.filter(({ config }) => config.type === "weather-forecast").length, 2);
});

test("a location that is added, renamed or removed changes only its own part", async () => {
  const hass = awake({ one: {}, two: {} });
  const { card, headings, find } = await put(Full, hass);
  const stays = find({ type: ADVICE_CARD, device_id: "one" });
  card.hass = { ...hass, devices: { ...hass.devices, two: { ...hass.devices.two, name: "SkyLuma Βόλος" } } };
  assert.deepEqual(headings(), ["Βόλος", "one"]);
  card.hass = awake({ one: {} });
  assert.deepEqual(headings(), ["one"]);
  assert.equal(find({ type: ADVICE_CARD, device_id: "one" }), stays);
  assert.equal(card._cards.size, find({ type: ADVICE_CARD }).parent.parent.childNodes.flatMap((one) => one.childNodes).length);
  card.hass = hass;
  assert.deepEqual(headings(), ["two", "one"]);
});

test("two locations with the same name are both there, and a name of the user is left as it is", async () => {
  const hass = awake({ one: {}, two: {} });
  hass.devices.one.name = "SkyLuma two";
  assert.deepEqual((await put(Full, hass)).headings(), ["two", "two"]);
  hass.devices.one.name_by_user = "SkyLuma at the lake";
  assert.deepEqual((await put(Full, hass)).headings(), ["two", "SkyLuma at the lake"]);
});

test("without weather a location has one tile, and afterwards the forecasts again", async () => {
  const hass = awake({ one: {}, two: {} });
  const weather = (state, place = "one") => ({ ...hass.states[`weather.called_${place}`], state });
  const withState = (state) => ({ ...hass, states: { ...hass.states, "weather.called_one": weather(state) } });
  for (const Element of [Weather, Full]) {
    for (const config of WEATHER_CHOICES.filter((choice) => Object.values(choice).some(Boolean))) {
      const { card, cards } = await put(Element, hass, config);
      const of = (place) => cards().filter((one) => one.config.entity === `weather.called_${place}`);
      const types = (place) => of(place).map((one) => one.config.type);
      const [before, other] = [of("one"), of("two")];
      const count = made.length;
      // Another condition is not another entity, and an unknown one has a forecast.
      for (const state of ["rainy", "unknown", "sunny"]) {
        card.hass = withState(state);
        assert.deepEqual(of("one"), before);
      }
      assert.equal(made.length, count);
      // As often as the integration is loaded again.
      for (let round = 0; round < 3; round += 1) {
        card.hass = withState("unavailable");
        assert.deepEqual(types("one"), ["tile"]);
        card.hass = hass;
        assert.deepEqual(of("one"), before);
      }
      // The other location keeps its cards.
      assert.deepEqual(of("two"), other);
    }
  }
});

test("a forecast subscribes anew after every reload, and at no other time", async () => {
  const hass = awake({ one: {}, two: {} });
  const { card, cards } = await put(Full, hass);
  const forecasts = cards().filter((one) => one.config.type === "weather-forecast");
  const all = cards();
  const subscribed = () => forecasts.map((one) => [one.config.entity, one.config.forecast_type, one.subscribed].join(" ")).sort();
  const expected = (one) =>
    ["one", "two"].flatMap((place) => ["daily", "hourly"].map((type) => `weather.called_${place} ${type} ${place === "one" ? one : 1}`));
  const arrive = (...states) => arriveAtOnce(card, hass, "weather.called_one", ...states.map(([state, last_changed]) => ({ state, last_changed })));
  assert.deepEqual(subscribed(), expected(1));
  // The same condition again, but never away.
  arrive(["rainy", "10:05"], ["sunny", "10:06"]);
  arrive(["unknown", "10:07"], ["sunny", "10:08"]);
  assert.deepEqual(subscribed(), expected(1));
  // Away and back at once, with the same condition and with another.
  arrive(["unavailable", "10:10"], ["sunny", "10:11"]);
  assert.deepEqual(subscribed(), expected(2));
  arrive(["unavailable", "10:12"], ["rainy", "10:13"]);
  assert.deepEqual(subscribed(), expected(3));
  arrive(["unavailable", "10:14"], ["unknown", "10:15"]);
  assert.deepEqual(subscribed(), expected(4));
  assert.deepEqual(cards(), all);
});

test("each forecast is a card of its own, however often the page is drawn and its settings change", async () => {
  const hass = awake({ one: {}, two: {} });
  for (const Element of [Weather, Full]) {
    const { card, cards, resize } = await put(Element, hass);
    const keys = () => cards().filter(({ config }) => config.type === "weather-forecast").map(({ config }) => `${config.entity} ${config.forecast_type}`).sort();
    const four = ["one daily", "one hourly", "two daily", "two hourly"].map((key) => `weather.called_${key}`);
    const all = cards();
    const count = made.length;
    for (let round = 0; round < 3; round += 1) {
      for (const width of [360, 800, 1200]) resize(width);
      for (const preview of [true, false]) card.preview = preview;
      card.setConfig({});
      card.hass = { ...hass };
      assert.deepEqual([keys(), new Set(cards()).size], [four, cards().length]);
    }
    assert.deepEqual(cards(), all);
    assert.equal(made.length, count);
    // One that is switched off goes, and the others stay the same cards.
    const hourly = cards().filter(({ config }) => config.forecast_type === "hourly");
    card.setConfig({ current: false, daily: false });
    assert.deepEqual(cards().filter(({ config }) => config.type === "weather-forecast"), hourly);
    card.setConfig({ hourly: false });
    assert.deepEqual(keys(), [four[0], four[2]]);
    card.setConfig({ device_id: "two" });
    assert.deepEqual(keys(), four.slice(2));
  }
});

test("a card that Home Assistant loads late, or asks to be made again, gets what it needs", async () => {
  const hass = awake();
  const { card, find } = await put(Full, hass);
  const first = find({ forecast_type: "daily" });
  let stopped = 0;
  const event = { stopPropagation: () => (stopped += 1) };
  const { updates } = first;
  first.listeners["ll-upgrade"](event);
  assert.equal(first.updates, updates + 1);
  first.listeners["ll-rebuild"](event);
  const second = find({ forecast_type: "daily" });
  assert.notEqual(second, first);
  assert.equal(second.last, hass);
  // One that is gone asks for nothing any more.
  const count = made.length;
  first.listeners["ll-rebuild"](event);
  assert.equal(made.length, count);
  assert.equal(stopped, 3);
  assert.equal(card._cards.size, made.length - 1);
});

test("the credit follows the theme in the card", async () => {
  const hass = awake();
  const { card, find } = await put(Weather, hass);
  assert.match(find({ type: "markdown" }).config.content, /openweather-[\w-]*\.(svg|png)|openweather/i);
  const light = find({ type: "markdown" }).config.content;
  card.hass = { ...hass, themes: { darkMode: true } };
  assert.notEqual(find({ type: "markdown" }).config.content, light);
  assert.equal(find({ type: "markdown" }).className, "note");
});

test("the list of cards shows one location, says which, and the whole page small", async () => {
  const hass = awake({ one: {}, two: {} });
  const small = await put(Full, hass, { card_style: "compact" }, { width: 360, around: {} });
  assert.deepEqual([small.example.hidden, small.example.textContent], [false, "Preview: two"]);
  // The label names it already, and the list has room for the main things only.
  assert.deepEqual(small.headings(), []);
  assert.equal(small.page.style["--columns"], 1);
  assert.equal(small.page.className, "small");
  const inside = (one) => one.cards().map(({ config }) => config);
  assert.deepEqual(inside(small).filter(({ type }) => type === "weather-forecast").map((one) => one.forecast_type), ["daily"]);
  assert.equal(inside(small).filter(({ type }) => type === "tile").length, 1);
  assert.equal(small.card.marks.example, true);
  assert.deepEqual(small.card._config.device_id, undefined);
  const weather = await put(Weather, hass, {}, { width: 360, around: {} });
  assert.deepEqual([weather.example.textContent, weather.page.className], ["Preview: two", "spread small"]);
  assert.equal(inside(weather).filter(({ type }) => type === "weather-forecast").length, 2);
  assert.equal((await put(Air, hass, {}, { width: 360, around: {} })).page.className, "spread");
  // With one location, or on a dashboard, there is nothing to explain.
  assert.equal((await put(Full, awake(), {}, { around: {} })).example.hidden, true);
  const used = await put(Full, hass);
  assert.equal(used.example.hidden, true);
  assert.deepEqual(used.headings(), ["two", "one"]);
  assert.equal(used.card.marks.example, false);
});

test("a card that is not on the screen waits for its width, and stops watching when it is gone", async () => {
  const { card, page, resize, cards } = await put(Full, awake(), {}, { width: 0 });
  assert.equal(page.childNodes.length, 0);
  resize(800);
  await new Promise(setImmediate);
  const before = cards();
  assert.ok(before.length);
  // Hidden for a while, as behind a tab.
  resize(0);
  assert.deepEqual(cards(), before);
  const observer = card._observer;
  assert.equal(observer.element, card);
  card.disconnectedCallback();
  assert.equal(observer.element, undefined);
  card.connectedCallback();
  assert.deepEqual([card._observer, observer.element], [observer, card]);
  assert.deepEqual(cards(), before);
});

test("a width that changes nothing draws nothing", async () => {
  const { card, resize } = await put(Full, awake(), {}, { width: 1200 });
  let drawn = 0;
  card._draw = () => (drawn += 1);
  resize(1300);
  assert.equal(drawn, 0);
  resize(800);
  assert.equal(drawn, 1);
});

test("a card for one location does not make the others uncertain during a restart", async () => {
  const hass = { ...awake({ one: {}, two: {} }), user: { is_admin: false } };
  const all = await put(Full, hass);
  await put(Full, hass, { device_id: "one" });
  all.card.hass = { ...hass, states: {}, config: { state: "STARTING" } };
  assert.deepEqual(all.headings(), ["two", "one"]);
});

test("what was uncertain while Home Assistant started is settled when it runs", async () => {
  const starting = { ...awake(), user: { is_admin: false }, states: {}, config: { state: "STARTING" } };
  const { card } = await put(Full, starting);
  let drawn = 0;
  card._draw = () => (drawn += 1);
  card.hass = { ...starting, config: { state: "STARTING" } };
  assert.equal(drawn, 0);
  card.hass = { ...starting, config: { state: "RUNNING" } };
  assert.equal(drawn, 1);
});

test("alone on a Panel view the card keeps the frames of what is in it", async () => {
  const { card } = await put(Full, awake());
  card.layout = "panel";
  assert.equal(card.marks.panel, true);
  card.layout = "grid";
  assert.equal(card.marks.panel, false);
});

test("each card asks for the room it needs", () => {
  assert.deepEqual([new Full().getGridOptions().columns, new Weather().getGridOptions().columns, new Air().getGridOptions().columns], ["full", 12, 12]);
  assert.ok(new Full().getCardSize() > new Weather().getCardSize());
});

test("in a card too a user sees only what they may see", async () => {
  const hass = { ...awake({ one: {}, two: {} }), user: { is_admin: false } };
  const only = (place) => ({ ...hass, states: Object.fromEntries(Object.entries(hass.states).filter(([id]) => hass.entities[id].device_id === place)) });
  assert.deepEqual((await put(Full, only("one"))).headings(), ["one"]);
  const none = await put(Full, only("neither"));
  assert.deepEqual(none.cards().map(({ config }) => config.content), [TEXTS.en.noAccessAtAll]);
  const chosen = await put(Full, only("one"), { device_id: "two" });
  assert.deepEqual(chosen.cards().map(({ config }) => config.content), [TEXTS.en.noAccess]);
});

test("the view is the page of the dashboard, for all locations or one, and leaves its title to the user", () => {
  const hass = awake({ one: {}, two: {} });
  const view = buildView(hass, { type: "custom:skyluma" });
  assert.deepEqual(Object.keys(view), ["type", "max_columns", "sections"]);
  assert.deepEqual(view.sections, sectionsOf(hass));
  const headings = (config) => buildView(hass, config).sections.flatMap(({ cards }) => cards).filter(({ type }) => type === "heading").map(({ heading }) => heading);
  assert.deepEqual(headings({ device_id: "one" }), ["one"]);
  assert.deepEqual(headings({ show_name: false }), []);
  // The dashboard is always for every location, whatever is written there.
  assert.deepEqual(sectionsOf(hass, { device_id: "one", show_name: false }), sectionsOf(hass));
});

test("the view follows its locations, and is left alone by everything else", async () => {
  const hass = awake({ one: {}, two: {} });
  const config = { type: "custom:skyluma" };
  const { sections } = await View.generate(config, hass);
  assert.deepEqual(sections, buildView(hass, config).sections);
  assert.equal(View.shouldRegenerate(config, hass, { ...hass, entities: { ...hass.entities, "light.new": { platform: "x" } } }), false);
  assert.equal(View.shouldRegenerate(config, hass, { ...hass, states: {} }), false);
  assert.equal(View.shouldRegenerate(config, hass, awake({ one: {} })), true);
  const renamed = { ...hass, devices: { ...hass.devices, one: { ...hass.devices.one, name: "SkyLuma Βόλος" } } };
  assert.equal(View.shouldRegenerate(config, hass, renamed), true);
  // A view for one location does not mind the others.
  const single = { type: "custom:skyluma", device_id: "two" };
  await View.generate(single, hass);
  assert.equal(View.shouldRegenerate(single, hass, renamed), false);
  await assert.rejects(View.generate({ daily: "yes" }, hass), /daily/);
});

/* ---------- Languages ---------- */

const LANGUAGES = Object.keys(TEXTS);

test("every language has all the words, with a place for the same values", () => {
  const shape = (words) =>
    Object.fromEntries(Object.entries(words).map(([key, word]) => [key, typeof word === "object" ? shape(word) : (word.match(/\{\w+\}/g) ?? []).sort()]));
  const flat = (words) => Object.values(words).flatMap((word) => (typeof word === "object" ? flat(word) : [word]));
  assert.equal(LANGUAGES.length, 16);
  for (const language of LANGUAGES) {
    assert.deepEqual(shape(TEXTS[language]), shape(TEXTS.en), language);
    // They are put into the page as they are.
    for (const word of flat(TEXTS[language])) assert.match(word, /^[^<>&]+$/, language);
  }
});

test("the card speaks the language of the user, and English where it has none", () => {
  const shown = (language) => {
    const hass = { ...home({ one: from("openweather", { ...sources(), feedback_status: { state: "previous" } }) }), language };
    return styles.map((style) => text(render(describe(hass, {}), style))).join();
  };
  for (const word of ["Την τελευταία φορά έκανε πολύ κρύο", "Ιστορικό και λεπτομέρειες", "Δεδομένα καιρού από το OpenWeather", "Επεξεργασία από το SkyLuma"]) {
    assert.ok(shown("el").includes(word), word);
    assert.ok(!shown("en").includes(word), word);
  }
  assert.equal(new Set(LANGUAGES.map(shown)).size, LANGUAGES.length);
  for (const language of ["cs", "constructor", undefined]) assert.equal(shown(language), shown("en"));
  for (const [region, language] of Object.entries({ "en-GB": "en", "pt-BR": "pt", "es-419": "es", nn: "nb", no: "nb" })) {
    assert.equal(shown(region), shown(language), region);
  }
});

test("a card on the page follows the language when it changes", () => {
  const hass = { ...home(), language: "en" };
  const card = place(hass);
  assert.match(card._view.html, /Too cold|too cold/);
  card.hass = { ...hass, language: "el" };
  assert.match(card._view.html, /Έκανε πολύ κρύο/);
  assert.doesNotMatch(card._view.html, /too cold/i);
});

test("a card on the page can go through every language and back", () => {
  const hass = { ...home(), language: "en" };
  const card = place(hass);
  const first = card._view.html;
  const seen = new Set();
  for (const language of LANGUAGES) {
    card.hass = { ...hass, language };
    seen.add(card._view.html);
  }
  assert.equal(seen.size, LANGUAGES.length);
  card.hass = hass;
  assert.equal(card._view.html, first);
});

test("the credit is the same whichever language Home Assistant writes it in", () => {
  // A Greek server and an English user, and the other way round.
  const greek = "Δεδομένα καιρού από το Open-Meteo.com (CC BY 4.0).";
  assert.equal(credit(sources({ weather: greek })).said, credit(sources()).said);
  const hass = { ...home({ one: sources() }), language: "el" };
  assert.match(text(render(describe(hass, {}), "tiles")), /Δεδομένα από το Open-Meteo\.com/);
});

test("lists and settings are in the language of the page", () => {
  const [offer] = window.customCards;
  const label = () => Card.getConfigForm().computeLabel({ name: "laundry" });
  assert.equal(label(), "Laundry drying");
  try {
    document.documentElement = { lang: "el" };
    assert.equal(offer.description, TEXTS.el.cardAbout);
    assert.equal(label(), "Άπλωμα ρούχων");
    assert.throws(() => checkConfig({ card_style: "x" }), /πρέπει να είναι/);
  } finally {
    delete document.documentElement;
  }
  assert.equal(offer.description, TEXTS.en.cardAbout);
});

/* ---------- The editor ---------- */

function openEditor(config = {}) {
  const made = [];
  document.createElement = () => (made.push({ configs: [], setConfig(config) { this.configs.push(config); } }), made.at(-1));
  FakeNode.prototype.append = function (child) {
    this.child = child;
  };
  const editor = new (defined.get("skyluma-dashboard-editor"))();
  editor.setConfig({ type: "custom:skyluma", ...config });
  const part = (id) => editor.shadowRoot.getElementById(id);
  return {
    editor,
    made,
    part,
    about: () => part("about").textContent,
    stored: () => editor.events.at(-1).detail.config,
    toggle: (option, checked) => part("shown").listeners.change({ target: { value: option, checked } }),
  };
}

test("the editor starts with Compact and everything shown, and tells every choice", () => {
  const { editor, made, part, about, stored, toggle } = openEditor();
  editor.hass = house({ one: {}, two: {} });
  assert.equal(part("compact").checked, true);
  assert.deepEqual(OPTIONS.map((option) => part(option).checked), [true, true, true]);
  assert.equal(about(), "Preview: two");
  part("styles").listeners.change({ target: { value: "tiles" } });
  assert.equal(part("tiles").checked, true);
  assert.deepEqual(stored(), { type: "custom:skyluma", card_style: "tiles" });
  toggle("laundry", false);
  assert.equal(part("laundry").checked, false);
  assert.deepEqual(stored(), { type: "custom:skyluma", card_style: "tiles", laundry: false });
  toggle("laundry", true);
  // Switched on again it is as if it had never been stored.
  assert.deepEqual(stored(), { type: "custom:skyluma", card_style: "tiles" });
  editor.hass = house({ one: {}, two: {} });
  const base = { type: "custom:skyluma-card", device_id: "two", show_name: false };
  assert.deepEqual(made.map((card) => card.configs), [
    [
      { ...base, card_style: "compact" },
      { ...base, card_style: "tiles" },
      { ...base, card_style: "tiles", laundry: false },
      { ...base, card_style: "tiles" },
    ],
  ]);
  assert.throws(() => editor.setConfig({ card_style: "round" }), /card_style/);
});

test("the card of the preview is only looked at: its button would rate a real recommendation", () => {
  const { editor, made } = openEditor();
  editor.hass = house();
  assert.equal(describe(made[0].hass, made[0].configs[0]).feedback.press, "button.renamed_one_8_td");
  assert.equal(editor.shadowRoot.getElementById("preview").child, made[0]);
  assert.match(editor.shadowRoot.innerHTML, /<div id="preview" inert><\/div>/);
});

test("the editor shows what is stored", () => {
  const { editor, part } = openEditor({ card_style: "tiles", riding: false });
  editor.hass = house();
  assert.deepEqual([part("tiles").checked, ...OPTIONS.map((option) => part(option).checked)], [true, true, true, false]);
});

test("the preview gets every new value", () => {
  const { editor, made } = openEditor();
  for (const hass of [house(), house(), house()]) {
    editor.hass = hass;
    assert.equal(made[0].hass, hass);
  }
  assert.equal(made[0].configs.length, 1);
});

test("the preview takes another location when its own is gone, and says which", () => {
  const { editor, made, part, about } = openEditor();
  editor.hass = house({ one: {}, two: {} });
  editor.hass = house({ one: {} });
  assert.equal(about(), "Preview: one");
  assert.equal(made[0].configs.at(-1).device_id, "one");
  editor.hass = house({});
  assert.match(about(), /no SkyLuma location/);
  assert.equal(part("preview").hidden, true);
  editor.hass = house({ one: {}, two: {} });
  assert.equal(about(), "Preview: two");
  assert.equal(part("preview").hidden, false);
  assert.equal(made.length, 1);
  assert.equal(editor.events, undefined);
});

test("the preview says why there is none", () => {
  const { editor, part, about, toggle } = openEditor();
  for (const early of [{ devices: null }, { entities: undefined }]) {
    editor.hass = { ...house(), ...early };
    assert.match(about(), /once your locations are loaded/);
  }
  editor.hass = house();
  assert.equal(about(), "Preview: one");
  for (const option of OPTIONS) toggle(option, false);
  assert.match(about(), /All recommendations are hidden.*weather and the air quality/);
  assert.equal(part("preview").hidden, true);
  toggle("riding", true);
  assert.equal(about(), "Preview: one");
  // The first location has nothing of what is shown, the second one does.
  editor.hass = house({ one: {}, two: { [RIDING]: null } });
  assert.equal(about(), "Preview: one");
  editor.hass = house({ one: { [RIDING]: null } });
  assert.match(about(), /No location has these recommendations enabled/);
});

test("a card keeps the location that was chosen for it", () => {
  assert.match(describe(house({ one: {}, two: {} }), { device_id: "gone" }).problem, /was not found/);
});

test("the editor is in the language of the user", () => {
  const { editor, about } = openEditor();
  editor.hass = { ...house({ one: {} }), language: "el" };
  assert.equal(about(), "Προεπισκόπηση: one");
});
