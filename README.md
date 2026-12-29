# ComfyUI-Cumpute — Cheap Unfiltered 736p HD Video (+ Audio) API Nodes

Run unfiltered 736p HD AI video with native synchronized audio (`$0.04/s` retail → `$0.0267/s` bulk; `$0.08–$0.12` per 3s clip, zero watermarks) directly inside **ComfyUI** — no local 24 GB+ VRAM GPU required.

## Nodes Included
- **Cumpute Text-to-Video + Audio (`text2va`)** — 3s / 5s / 7s / 10s, portrait or landscape
- **Cumpute 1-3 Ref Image-to-Video + Audio (`ref2va`)** — plug 1–3 ComfyUI `IMAGE` tensors straight into `ref_1`, `ref_2`, `ref_3` for character, outfit, and pose consistency
- **Cumpute First/Last-Frame Video (`fl2va`)** — frame-exact transitions and clip chaining

Every node supports **`shred_after_download`** (default `True`) to hard-shred the remote copy via `DELETE /v1/jobs/{jobId}` immediately after saving locally.

## Install

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/cumpute-coder/ComfyUI-Cumpute.git
```

Set `CUMPUTE_API_KEY="h3_live_..."` in your environment (or paste into the node's `api_key` input).
Need a free test key? Sign in with [Telegram (`@CumputeXYZBot`)](https://t.me/CumputeXYZBot?start=studio) and mint a key at [`cumpute.xyz/account`](https://cumpute.xyz/account) — includes **6 free 3s clips** (`$0` upfront).

## License
MIT (`cumpute-coder`). 18+ adults only.
