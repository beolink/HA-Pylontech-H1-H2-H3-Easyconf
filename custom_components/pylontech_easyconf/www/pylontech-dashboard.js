// Pylontech Easyconf: the dashboard strategy.
//
// Served by the integration and loaded in the frontend by it (dashboard.py),
// so there is no resource to add. A dashboard whose raw configuration is
//
//   strategy:
//     type: custom:pylontech-easyconf
//
// asks the integration for its tabs each time it is opened: an overview, the
// modules and the cells of every battery set up, drawn from their current
// entities with cards Home Assistant ships. `language: sv` (or `en`) under
// `type` pins the language; otherwise it follows the user's profile. Nothing
// is stored, and "Take control" in the dashboard's menu turns it into an
// ordinary dashboard of the user's own.

const STRATEGY_TAG = "ll-strategy-dashboard-pylontech-easyconf";
const WS_TYPE = "pylontech_easyconf/dashboard";

const Base = typeof HTMLElement !== "undefined" ? HTMLElement : class {};

class PylontechDashboardStrategy extends Base {
  static async generate(config, hass) {
    const lang = (config && config.language) || (hass.locale && hass.locale.language) || hass.language;
    return hass.callWS({ type: WS_TYPE, ...(lang ? { language: String(lang) } : {}) });
  }
}

if (typeof customElements !== "undefined" && !customElements.get(STRATEGY_TAG)) {
  customElements.define(STRATEGY_TAG, PylontechDashboardStrategy);
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { PylontechDashboardStrategy, STRATEGY_TAG, WS_TYPE };
}
