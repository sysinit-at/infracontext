# Vendored assets

## vis-network-10.1.7.min.js

- Origin: <https://unpkg.com/vis-network@10.1.7/standalone/umd/vis-network.min.js>
- Version: 10.1.7 (standalone UMD build; keep in sync with `_VIS_VERSION` in `../render.py`)
- SHA-256: `fac798962e6408f2be778cf5493278ab68da1f69f3efaa753f24e2ed2ff392af`
- License: dual-licensed (Apache-2.0 OR MIT) — see the banner in the file.

Inlined into `ic graph render` HTML output so rendered pages work offline.
`--cdn` restores the `<script src>` form. When bumping the version, update
`_VIS_VERSION` and `_VIS_INTEGRITY`, re-verify the hashes, and confirm the bundle still
contains no `</script>` sequence (it is embedded in an inline `<script>` tag).

## 3d-force-graph-1.80.3.min.js

- Origin: <https://unpkg.com/3d-force-graph@1.80.3/dist/3d-force-graph.min.js>
- Version: 1.80.3 (standalone UMD build with three.js bundled; keep in sync
  with `_FG3D_VERSION` in `../render3d.py`)
- SHA-256: `fd64043e151d161e2d88dcd6caeddabf55a314ee8b98f64f0db5d9d02596f634`
- License: MIT (© Vasco Asturiano) — see the banner in the file.

Inlined into `ic graph render -f 3d` output (same offline/no-`</script>`
rules as above).
