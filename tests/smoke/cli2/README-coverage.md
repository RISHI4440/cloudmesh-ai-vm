**Which `cmx vm …` commands are **not** exercised by the current `tests/smoke/cli2` suite?**

The CLI‑2 smoke‑test suite only verifies the *core lifecycle* of a VM (provider
selection, start / list / stop / delete, image & flavor discovery, basic
key‑management, security‑group listing, ssh‑config, shelve/unshelve and the
final benchmark output).  All other sub‑commands that exist under the
`cmx vm` click group (and the whole `cmx container` group) are left untouched.

Below is a compact table that groups the missing commands by feature area.
Items in **bold** are the ones that *are* covered by the suite – everything else
is **not** covered.

| Feature / Sub‑group | Commands (sub‑command name) | Covered by CLI‑2? |
|---------------------|----------------------------|-------------------|
| **Provider** | `provider list` , `provider set` | ✅ |
|                | `provider get` , `provider info` | ❌ |
| **VM lifecycle** | `start` , `list` , `stop` , `delete` | ✅ |
|                | `restart` | ❌ |
|                | `reset` | ❌ |
|                | `suspend` | ❌ |
|                | `unshelve` , `shelve` | ✅ |
|                | `purge` (delete all VMs) | ❌ |
| **Images & Flavors** | `image` , `flavor` | ✅ |
| **Key management** (the `vm key …` group) | `key upload` , `key delete` | ✅ |
|                | `key list` | ❌ |
|                | `key scan` | ❌ |
|                | `key verify` | ❌ |
| **Security** | `security-group` (list, create, assign, …) | ✅ (list only) |
|                | `security-group create` , `security-group delete` , `security-group assign` … | ❌ |
| **SSH helpers** | `ssh-config` | ✅ |
|                | `ssh` (run an interactive session) | ❌ |
|                | `run` (run an arbitrary command on the VM) | ❌ |
| **Info / Status** | `info` (detailed VM info) | ❌ |
|                | `status` (json‑ or table‑style status) | ❌ |
| **Console / Horizon** | `console` (open a console to the VM) | ❌ |
|                | `horizon` (open OpenStack Horizon UI) | ❌ |
| **Account / Cloud** | `account` (cloud account summary) | ❌ |
|                | `cloud` (cloud‑wide operations) | ❌ |
| **IP management** | `ip assign` , `ip release` | ❌ |
| **Configuration** (the `vm config …` sub‑group) | `config get` , `config set` , `config list` , `config init` | ❌ |
| **Doctor** | `doctor` (cloud health check) | ❌ |
| **Reservation** | `reservation duration` (set a reservation) | ❌ |
| **Container commands** (completely separate click group `cmx container …`) | `container list` , `container run` , `container start` , `container stop` , `container delete` , `container info` , `container image` , `container login` , `container restart` , `container suspend` , `container security-group` … | **All** ❌ (none of the container‑related commands are part of the CLI‑2 suite) |

### Summary

- **Covered** (the eight phases A‑E + benchmark):
  `provider list / set`, `start`, `list`, `stop`, `delete`, `image`, `flavor`,
  `key upload / delete`, `security-group list`, `ssh-config`, `shelve`,
  `unshelve`, plus the benchmark payload generation.

- **Not covered**: the majority of the VM command surface (account, cloud,
  console, horizon, info, status, reset, restart, suspend, purge, ip assign/
  release, config get/set/list/init, doctor, reservation, provider get/info)
  and **all container commands**.

If you want full coverage you could add new numbered test modules (e.g. `10_test_h_account.py`, `11_test_i_ip.py`, …) that use the existing fixtures (`provider`, `runner`, `cli_cfg`, `provider_info`) and the `run_cli` helper to exercise each missing sub‑command, following the same pattern as the existing phases. This would give a complete smoke‑test matrix for the entire `cmx` CLI.
