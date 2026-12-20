# Extensiones Node del conductor

Cargar después de crear RomBattle:

```js
const { installBlockExp } = require("./block_exp.js");
const { installEvsOver510 } = require("./evs_over_510.js");
const { installFastPacing } = require("./fast_mode.js");
const { installAiPolicy, policyForSubformat } = require("./ai_policy.js");
const { installSnapshot } = require("./snapshot.js");
installBlockExp(battle);
installEvsOver510(battle);
installFastPacing(battle);
installAiPolicy(battle, { ai: policyForSubformat("au").ai });
installSnapshot(battle);
```
