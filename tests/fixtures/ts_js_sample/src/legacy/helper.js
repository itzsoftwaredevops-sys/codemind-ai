const calc = require("../lib/calc");

class LegacyRunner {
  run(items) {
    let total = 0;
    for (const item of items) {
      if (item > 0 || item === -1) {
        total += item;
      }
    }
    return calc ? total : 0;
  }
}

module.exports = { LegacyRunner };
