# Mintlify validation

Use Node.js 22.20+ or 24 LTS with npm. Install the pinned CLI and its native optional dependencies from the repository root:

```sh
npm --prefix scripts/mintlify ci --include=optional --ignore-scripts
npm --prefix scripts/mintlify run validate
npm --prefix scripts/mintlify run links
```

Full validation must report both `passed: true` and `build: { ran: true, passed: true }`. Do not add `--no-build` for the final check. The command runs all default rules and the full-site strict build, including Research and Whitepapers.

To check rendered pages:

```sh
npm --prefix scripts/mintlify run preview -- --port 3147
# In another terminal:
python3 scripts/research/check-mintlify-render.py --base-url http://localhost:3147
```

The render check requests every route in the two navigation tabs and checks its HTTP status, rendered heading, and server/math error markers. It does not replace browser interaction testing.

Mintlify downloads its preview client and writes its cache under `~/.mintlify/previews`. An agent sandbox must permit those writes and the local preview server. The macOS Codex runtime used for the November 29 validation also required the command's normal, unrestricted process context to load the native Sharp dependency. No application signing or system security settings were changed.

The earlier temporary installation mixed Sharp 0.33.5 with a WASM fallback and an incompatible transitive runtime. A clean native ARM64 install resolved startup for the full validation run. This package intentionally uses the CLI's declared native dependencies, without a WASM override or validator patches.

References: [Mintlify CLI installation](https://www.mintlify.com/docs/cli/install), [Sharp installation](https://sharp.pixelplumbing.com/install/).
